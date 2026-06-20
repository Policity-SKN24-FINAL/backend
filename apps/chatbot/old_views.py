"""
apps//views.py
======================
Django-side HTTP clients for the two FastAPI LLM endpoints.

Flow
----
POST /chat/recommendations
    1. Resolve user_interests → category names (MySQL)
    2. POST  →  FastAPI /recommendations  (Qdrant vector search)
    3. Fetch InfoCard rows by returned card_ids (MySQL)
    4. Persist ChatSession + ChatMessage + ChatMsgCard
    5. Return card list to frontend

POST /chat/message
    1. Load active ChatSession + last ChatSummary + recent ChatMessages
    2. POST  →  FastAPI /chat  (intent routing, RAG, bias check)
    3. Persist ChatMessage + ChatMsgCard + ChatSummary if compressed
    4. Return routing result + answer/recommendations to frontend
"""

import logging
import os
from typing import Any

import httpx
from django.conf import settings
from django.db import models, transaction
from dotenv import load_dotenv
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.cards.models import InfoCard
from apps.users.models import User as ServiceUser, UserInterest
from .models import ChatMessage, ChatMsgCard, ChatSession, ChatSummary


class IsFirstChatView(APIView):
    """GET /api/chatbot/is-first-chat/ — returns whether the user has ever had a chat session."""

    permission_classes = [IsAuthenticated]

    def get(self, request: Request) -> Response:
        try:
            user = _resolve_service_user(request.user)
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        has_session = ChatSession.objects.filter(user=user).exists()
        return Response({"is_first_chat": not has_session}, status=status.HTTP_200_OK)


load_dotenv()

logger = logging.getLogger(__name__)

        

def _resolve_service_user(auth_user) -> ServiceUser:
    """Django auth.User → custom apps.users.User (email 기준)."""
    try:
        return ServiceUser.objects.get(email=auth_user.email)
    except ServiceUser.DoesNotExist:
        raise ValueError(f"No service user found for email {auth_user.email}")

# ── FastAPI base URL (set in settings.py / .env) ─────────────────────────────
# e.g. LLM_SERVER_URL = "http://llm-server:8001"
LLM_SERVER_URL = os.getenv("LLM_SERVER_URL")
LLM_TIMEOUT: float  = getattr(settings, "LLM_TIMEOUT", 30.0)

# RECOMMENDATIONS_URL = f"{LLM_SERVER_URL}/chat/recommendations"
CHAT_URL = f"{LLM_SERVER_URL}/chat/message"


# ─────────────────────────────────────────────────────────────────────────────
#  Helper: call FastAPI
# ─────────────────────────────────────────────────────────────────────────────

def _post_llm(path: str, payload: dict) -> dict[str, Any]:
    """
    POST to the FastAPI LLM server and return the parsed JSON body.
    Raises httpx.HTTPStatusError on 4xx/5xx.
    """
    url = f"{LLM_SERVER_URL}{path}"
    with httpx.Client(timeout=LLM_TIMEOUT) as client:
        resp = client.post(url, json=payload)
    resp.raise_for_status()
    return resp.json()


# ─────────────────────────────────────────────────────────────────────────────
#  GET /chat/history  &  GET/DELETE /chat/history/<id>
# ─────────────────────────────────────────────────────────────────────────────

class ChatHistoryListView(APIView):
    """
    List the requesting user's chat sessions (most recently updated first),
    for rendering the history sidebar.

    Response
    --------
    {
        "sessions": [
            {
                "chat_session_id": 42,
                "session_title": "청년 월세 지원 정책",
                "created_at": "...",
                "updated_at": "..."
            },
            ...
        ]
    }
    """

    permission_classes = [IsAuthenticated]

    def get(self, request: Request) -> Response:
        try:
            user = _resolve_service_user(request.user)
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        sessions = (
            ChatSession.objects.filter(user=user, is_delete=0)
            .order_by("-updated_at")
        )

        return Response(
            {
                "sessions": [
                    {
                        "chat_session_id": s.chat_session_id,
                        "session_title":   s.session_title,
                        "created_at":      s.created_at,
                        "updated_at":      s.updated_at,
                    }
                    for s in sessions
                ],
            },
            status=status.HTTP_200_OK,
        )


class ChatHistoryDetailView(APIView):
    """
    GET    /chat/history/<chat_session_id>/  → full message log for a session
    DELETE /chat/history/<chat_session_id>/  → soft-delete a session

    GET response
    ------------
    {
        "chat_session_id": 42,
        "session_title": "청년 월세 지원 정책",
        "messages": [
            {
                "chat_msg_id": 88,
                "input": "...",
                "output": "...",
                "is_memory": 1,
                "created_at": "...",
                "cards": [ { "card_id": 7, "card_title": "...", ... }, ... ]
            },
            ...
        ]
    }
    """

    permission_classes = [IsAuthenticated]

    def _get_session(self, request: Request, chat_session_id: int) -> ChatSession | None:
        user = _resolve_service_user(request.user)
        return ChatSession.objects.filter(
            chat_session_id=chat_session_id, user=user, is_delete=0
        ).first()

    def get(self, request: Request, chat_session_id: int) -> Response:
        try:
            session = self._get_session(request, chat_session_id)
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        if session is None:
            return Response({"detail": "Chat session not found."}, status=status.HTTP_404_NOT_FOUND)

        messages = (
            ChatMessage.objects.filter(chat_session=session)
            .order_by("created_at")
            .prefetch_related("recommended_cards__card__category")
        )

        def serialize_msg(msg: ChatMessage) -> dict[str, Any]:
            cards = [
                {
                    "chat_msg_card_id": link.chat_msg_card_id,
                    "is_selected":   link.is_selected,
                    "card_id":       link.card.pk,
                    "category_id":   link.card.category_id,
                    "category_name": link.card.category.category_name,
                    "type":          link.card.type,
                    "card_title":    link.card.card_title,
                    "intro":         link.card.intro,
                    "summary":       link.card.summary,
                    "core_content":  link.card.core_content,
                    "perspectives":  link.card.perspectives,
                    "debate_topic":  link.card.debate_topic,
                    "created_at":    link.card.created_at,
                    "updated_at":    link.card.updated_at,
                }
                for link in msg.recommended_cards.all()
            ]
            return {
                "chat_msg_id": msg.chat_msg_id,
                "input":       msg.input,
                "output":      msg.output,
                "is_memory":   msg.is_memory,
                "created_at":  msg.created_at,
                "cards":       cards,
            }

        return Response(
            {
                "chat_session_id": session.chat_session_id,
                "session_title":   session.session_title,
                "messages":        [serialize_msg(m) for m in messages],
            },
            status=status.HTTP_200_OK,
        )

    def patch(self, request: Request, chat_session_id: int) -> Response:
        try:
            session = self._get_session(request, chat_session_id)
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        if session is None:
            return Response({"detail": "Chat session not found."}, status=status.HTTP_404_NOT_FOUND)

        title = request.data.get("session_title", "").strip()
        if not title:
            return Response({"detail": "session_title is required."}, status=status.HTTP_400_BAD_REQUEST)

        session.session_title = title[:100]
        session.save(update_fields=["session_title"])
        return Response({"session_title": session.session_title}, status=status.HTTP_200_OK)

    def delete(self, request: Request, chat_session_id: int) -> Response:
        try:
            session = self._get_session(request, chat_session_id)
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        if session is None:
            return Response({"detail": "Chat session not found."}, status=status.HTTP_404_NOT_FOUND)

        session.is_delete = 1
        session.save(update_fields=["is_delete"])
        return Response(status=status.HTTP_204_NO_CONTENT)


# ─────────────────────────────────────────────────────────────────────────────
#  PATCH /chat/cards/<chat_msg_card_id>/select/
# ─────────────────────────────────────────────────────────────────────────────

class ChatMsgCardSelectView(APIView):
    """
    PATCH /chat/cards/<chat_msg_card_id>/select/  → mark a recommended card as selected.

    Sets CHAT_MSG_CARDS.is_selected = 1 for the given row, scoped to the
    requesting user's own chat sessions.
    """

    permission_classes = [IsAuthenticated]

    def patch(self, request: Request, chat_msg_card_id: int) -> Response:
        try:
            user = _resolve_service_user(request.user)
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        link = ChatMsgCard.objects.filter(
            chat_msg_card_id=chat_msg_card_id,
            chat_message__chat_session__user=user,
        ).first()
        if link is None:
            return Response({"detail": "Card not found."}, status=status.HTTP_404_NOT_FOUND)

        if link.is_selected != 1:
            link.is_selected = 1
            link.save(update_fields=["is_selected"])

        return Response(
            {"chat_msg_card_id": link.chat_msg_card_id, "is_selected": link.is_selected},
            status=status.HTTP_200_OK,
        )


# ─────────────────────────────────────────────────────────────────────────────
#  POST (OLD) /chat/recommendations -> (UPDATED/CONSOLIDATED) /chat/message
# ─────────────────────────────────────────────────────────────────────────────

class RecommendationsView(APIView):
    """
    First-chat card recommendations.

    Called when the user opens a brand-new chat session with no history.
    Django resolves the user's interest categories from MySQL, then asks
    the FastAPI server to vector-search the Qdrant cards collection.

    Request body
    ------------
    {
        "last_20_msgs": "<optional serialised recent chat text>"
    }

    Response
    --------
    {
        "chat_session_id": 42,
        "cards": [
            { "card_id": 7, "title": "청년 주거급여", ... },
            ...
        ]
    }
    """

    permission_classes = [IsAuthenticated]

    def post(self, request: Request) -> Response:
        try:
            user = _resolve_service_user(request.user)
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        # ── 1. Resolve category names from UserInterest ───────────────────────
        # Adjust the field/related-name path to match your UserInterest model.
        category_names: list[str] = list(
            UserInterest.objects.filter(user=user)
            .values_list("category__category_name", flat=True)
        )
        if not category_names:
            return Response(
                {"detail": "No interests found for this user."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Fetch the user's last 20 chat messages across all sessions from the DB
        recent_msgs_qs = (
            ChatMessage.objects
            .filter(chat_session__user=user, chat_session__is_delete=0)
            .order_by("-created_at")[:20]
        )
        recent_msgs_list = list(reversed(recent_msgs_qs))
        if recent_msgs_list:
            import json as _json
            last_20_msgs: str | None = _json.dumps(
                [{"input": m.input, "output": m.output} for m in recent_msgs_list],
                ensure_ascii=False,
            )
        else:
            last_20_msgs = None

        # ── 2. Call FastAPI /chat/recommendations ──────────────────────────────────
        try:
            with httpx.Client(timeout=LLM_TIMEOUT) as client:
                resp = client.post(
                    CHAT_URL,
                    # old RECOMMENDATIONS_URL,
                    json={
                        "user_id": user.pk,
                        "target_categories": category_names,
                        "last_20_msgs": last_20_msgs,
                        "is_new_session": True,
                    },
                )
            resp.raise_for_status()
            llm_resp = resp.json()
            llm_message = llm_resp.get("message", "")
        except httpx.HTTPStatusError as exc:
            logger.error("FastAPI /recommendations error: %s", exc.response.text)
            return Response(
                {"detail": "LLM server error.", "llm_detail": exc.response.json()},
                status=status.HTTP_502_BAD_GATEWAY,
            )
        except httpx.RequestError as exc:
            logger.error("FastAPI /recommendations unreachable: %s", exc)
            return Response(
                {"detail": "LLM server unreachable."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        # llm_resp["results"] = [{ "id": "<qdrant_id>", "title": ..., "payload": {...} }, ...]
        # The Qdrant point payload should contain a "card_id" field that matches
        # the primary key in the InfoCard MySQL table. Only the top 3 hits are used.
        card_ids: list[int] = []
        qdrant_hits = llm_resp.get("results", [])[:3]
        for hit in qdrant_hits:
            payload = hit.get("payload") or {}
            raw_card_id = payload.get("card_id")
            if raw_card_id is not None:
                try:
                    card_ids.append(int(raw_card_id))
                except (TypeError, ValueError):
                    logger.warning("Non-integer card_id in Qdrant payload: %s", raw_card_id)

        # ── 3. Fetch InfoCard rows from MySQL ────────────────────────────────
        cards_qs = InfoCard.objects.select_related("category").filter(pk__in=card_ids)
        card_map = {c.pk: c for c in cards_qs}
        # Preserve Qdrant ranking order
        ordered_cards = [card_map[cid] for cid in card_ids if cid in card_map]

        # ── 4. Return cards to frontend (no DB writes — session/messages are
        #       created only when the user actually sends their first query) ──
        return Response(
            {
                "message": llm_message,
                "cards": [
                    {
                        "card_id":       card.pk,
                        "category_id":   card.category_id,
                        "category_name": card.category.category_name,
                        "type":          card.type,
                        "card_title":    card.card_title,
                        "intro":         card.intro,
                        "summary":       card.summary,
                        "core_content":  card.core_content,
                        "perspectives":  card.perspectives,
                        "debate_topic":  card.debate_topic,
                        "created_at":    card.created_at,
                        "updated_at":    card.updated_at,
                    }
                    for card in ordered_cards
                ],
            },
            status=status.HTTP_200_OK,
        )


# ─────────────────────────────────────────────────────────────────────────────
#  POST /chat/message
# ─────────────────────────────────────────────────────────────────────────────

class ChatView(APIView):
    """
    Main chatbot turn.

    Django loads session state from MySQL, calls FastAPI /chat, then
    persists whatever the LLM server returns.

    Request body
    ------------
    {
        "chat_session_id": 42,
        "card_id": "7",          // optional — the card currently open
        "user_query": "이 카드 신청 조건이 뭐야?"
    }

    Response
    --------
    {
        "routing": "card_inquiry",          // "daily_life" | "card_inquiry" | "recommend"
        "answer": "...",                    // present when routing == card_inquiry | daily_life
        "recommendations": [7, 12, 3],     // present when routing == recommend
        "chat_session_id": 42,
        "chat_msg_id": 88
    }
    """

    permission_classes = [IsAuthenticated]

    def post(self, request: Request) -> Response:
        try:
            user = _resolve_service_user(request.user)
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        data        = request.data
        user_query: str       = data.get("user_query", "").strip()
        card_id: str | None   = data.get("card_id")
        session_id: int | None = data.get("chat_session_id")
        reco_card_ids: list   = data.get("reco_card_ids") or []
        reco_message: str     = data.get("reco_message", "").strip() or "오늘의 카드 추천이야. 뭐든지 물어봐! 😊"
        selected_reco_card_id: str | None = str(data.get("selected_reco_card_id", "") or "")

        if not user_query:
            return Response(
                {"detail": "user_query is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # ── 1. Load or create ChatSession ────────────────────────────────────
        if session_id:
            try:
                session = ChatSession.objects.get(
                    chat_session_id=session_id, user=user, is_delete=0
                )
            except ChatSession.DoesNotExist:
                return Response(
                    {"detail": "Chat session not found."},
                    status=status.HTTP_404_NOT_FOUND,
                )
        else:
            session = ChatSession.objects.create(
                user=user,
                session_title=user_query[:50],
            )

        # Rename auto-generated recommendation titles once the user actually
        # speaks — the first real message is a much more useful label than
        # the generic "추천 카드 (...)" title set by RecommendationsView.
        has_real_message = ChatMessage.objects.filter(
            chat_session=session
        ).exclude(input="").exists()
        if not has_real_message and session.session_title != user_query[:50]:
            session.session_title = user_query[:50]
            session.save(update_fields=["session_title"])

        # ── 2. Load chat history from ChatMessages ───────────────────────────
        recent_msgs = (
            ChatMessage.objects.filter(chat_session=session)
            .order_by("-created_at")[:20]
        )
        chat_history: list[dict] = []
        for msg in reversed(recent_msgs):           # oldest → newest
            if msg.input:
                chat_history.append({"role": "user",      "content": msg.input})
            if msg.output:
                chat_history.append({"role": "assistant", "content": msg.output})

        # ── 3. Load latest ChatSummary ────────────────────────────────────────
        latest_summary_obj = (
            ChatSummary.objects.filter(chat_session=session)
            .order_by("-created_at")
            .first()
        )
        chat_summary: str = latest_summary_obj.chat_summary if latest_summary_obj else ""

        # ── 4. Derive daily_life_conversation_count ───────────────────────────
        # Count non-memory (daily-life) messages in this session.
        daily_life_count: 0 #default is 0 but if LLM considers the user query to be daily life then daily_life_count should be incremented
        # daily_life_count: int = ChatMessage.objects.filter(
        #     chat_session=session, is_memory=0
        # ).count()

        # ── 4b. Resolve user interest categories ─────────────────────────────
        category_names: list[str] = list(
            UserInterest.objects.filter(user=user)
            .values_list("category__category_name", flat=True)
        )
        target_categories: list[str] | None = category_names if category_names else None

        # ── 4c. Fetch last 20 messages across all sessions ───────────────────
        import json as _json
        recent_all_msgs_qs = (
            ChatMessage.objects
            .filter(chat_session__user=user, chat_session__is_delete=0)
            .order_by("-created_at")[:20]
        )
        recent_all_msgs_list = list(reversed(recent_all_msgs_qs))
        last_20_msgs: str | None = (
            _json.dumps(
                [{"input": m.input, "output": m.output} for m in recent_all_msgs_list],
                ensure_ascii=False,
            )
            if recent_all_msgs_list else None
        )

        # ── 5. Call FastAPI /chat/message ─────────────────────────────────────────────
        llm_payload = {
            "user_id":                        str(user.pk),
            "user_query":                     user_query,
            "card_id":                        card_id,
            "chat_session_id":                str(session.chat_session_id),
            "chat_history":                   chat_history,
            "chat_summary":                   chat_summary,
            "daily_life_conversation_count":  daily_life_count,
            "foul_count":                     user.foul_count,
            "target_categories":              target_categories,
            "last_20_msgs":                   last_20_msgs,
        }

        try:
            llm_resp = _post_llm("/chat/message", llm_payload)
            # llm_resp = _post_llm("/chat/message/stream", llm_payload)
        except httpx.HTTPStatusError as exc:
            logger.error("FastAPI /chat error: %s", exc.response.text)
            try:
                err_body = exc.response.json()
            except Exception:
                err_body = {}
            detail_body = err_body.get("detail")
            if isinstance(detail_body, dict) and detail_body.get("error") == "profanity_detected":
                llm_foul_count = detail_body.get("foul_count")
                if llm_foul_count is not None:
                    user.__class__.objects.filter(pk=user.pk).update(foul_count=llm_foul_count)
                    user.foul_count = llm_foul_count
                else:
                    user.__class__.objects.filter(pk=user.pk).update(
                        foul_count=models.F("foul_count") + 1
                    )
                    user.refresh_from_db(fields=["foul_count"])
                if session.session_title == user_query[:50]:
                    session.session_title = "제목 없음"
                    session.save(update_fields=["session_title"])
                return Response(
                    {
                        "error":      "profanity_detected",
                        "reason":     detail_body.get("reason", ""),
                        "censored":   detail_body.get("censored", ""),
                        "foul_count": user.foul_count,
                    },
                    status=status.HTTP_200_OK,
                )
            return Response(
                {"detail": "LLM server error.", "llm_detail": err_body},
                status=status.HTTP_502_BAD_GATEWAY,
            )
        except httpx.RequestError as exc:
            logger.error("FastAPI /chat unreachable: %s", exc)
            return Response(
                {"detail": "LLM server unreachable."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        # Profanity gate — FastAPI returns this instead of a normal response
        if llm_resp.get("error") == "profanity_detected":
            llm_foul_count = llm_resp.get("foul_count")
            if llm_foul_count is not None:
                user.__class__.objects.filter(pk=user.pk).update(foul_count=llm_foul_count)
                user.foul_count = llm_foul_count
            else:
                user.__class__.objects.filter(pk=user.pk).update(
                    foul_count=models.F("foul_count") + 1
                )
                user.refresh_from_db(fields=["foul_count"])
            if session.session_title == user_query[:50]:
                session.session_title = "제목 없음"
                session.save(update_fields=["session_title"])
            return Response(
                {
                    "error":      "profanity_detected",
                    "reason":     llm_resp.get("reason"),
                    "censored":   llm_resp.get("censored"),
                    "foul_count": user.foul_count,
                },
                status=status.HTTP_200_OK,
            )
        routing:         str       = llm_resp.get("routing", "card_inquiry")
        answer:          str       = llm_resp.get("answer") or ""
        recommendations: list[str] = llm_resp.get("recommendations") or []
        was_compressed:  bool      = llm_resp.get("history_was_compressed", False)
        new_summary:     str       = llm_resp.get("chat_summary", "")
        updated_count:   int       = llm_resp.get("daily_life_conversation_count", daily_life_count)
        resp_foul_count: int | None = llm_resp.get("foul_count")

        # ── 6. Persist results ────────────────────────────────────────────────
        with transaction.atomic():

            # Save the initial recommendation cards as a system-initiated message
            # when a brand-new session is being created for the first time.
            if not session_id and reco_card_ids:
                try:
                    reco_ids_int = [int(cid) for cid in reco_card_ids]
                except (TypeError, ValueError):
                    reco_ids_int = []
                if reco_ids_int:
                    reco_cards_qs = InfoCard.objects.filter(pk__in=reco_ids_int)
                    reco_card_map = {c.pk: c for c in reco_cards_qs}
                    initial_msg = ChatMessage.objects.create(
                        chat_session=session,
                        input="",
                        output=reco_message,
                        is_memory=0,
                    )
                    ChatMsgCard.objects.bulk_create([
                        ChatMsgCard(
                            chat_message=initial_msg,
                            card=reco_card_map[cid],
                            is_selected=1 if str(cid) == selected_reco_card_id else 0,
                        )
                        for cid in reco_ids_int
                        if cid in reco_card_map
                    ])

            # is_memory=1  → card_inquiry (kept in long-term context)
            # is_memory=0  → daily_life / recommend (ephemeral)
            is_memory = 1 if routing == "card_inquiry" else 0

            msg = ChatMessage.objects.create(
                chat_session=session,
                input=user_query,
                output=answer,
                is_memory=is_memory,
            )

            # Save the card being discussed (from card_id param) into CHAT_MSG_CARDS
            if card_id:
                try:
                    discussed_card = InfoCard.objects.get(pk=int(card_id))
                    ChatMsgCard.objects.create(
                        chat_message=msg,
                        card=discussed_card,
                        is_selected=1,
                    )
                except (InfoCard.DoesNotExist, TypeError, ValueError):
                    logger.warning("card_id %s not found or invalid, skipping ChatMsgCard creation", card_id)

            # Save recommended card links if routing == "recommend"
            if recommendations:
                card_ids_int = []
                for raw in recommendations:
                    try:
                        card_ids_int.append(int(raw))
                    except (TypeError, ValueError):
                        pass

                cards_qs = InfoCard.objects.filter(pk__in=card_ids_int)
                card_map = {c.pk: c for c in cards_qs}
                ChatMsgCard.objects.bulk_create([
                    ChatMsgCard(chat_message=msg, card=card_map[cid], is_selected=0)
                    for cid in card_ids_int
                    if cid in card_map
                ])

            # Persist new summary only when the LLM server compressed history
            if was_compressed and new_summary:
                ChatSummary.objects.create(
                    chat_session=session,
                    chat_summary=new_summary,
                    is_memory=0,        # 0 = 사용 중
                )
                # 이전 요약 비활성화
                if latest_summary_obj:
                    latest_summary_obj.is_memory = 1
                    latest_summary_obj.save(update_fields=["is_memory"])

            # Sync foul_count from LLM response if provided
            if resp_foul_count is not None:
                user.__class__.objects.filter(pk=user.pk).update(foul_count=resp_foul_count)
                user.foul_count = resp_foul_count

            # Keep session updated_at fresh
            session.save(update_fields=["updated_at"])

        # ── 7. Return to frontend ─────────────────────────────────────────────
        response_body: dict[str, Any] = {
            "chat_session_id": session.chat_session_id,
            "chat_msg_id":     msg.chat_msg_id,
            "routing":         routing,
            "foul_count":      user.foul_count,
        }

        if routing in ("daily_life", "card_inquiry"):
            response_body["answer"] = answer

        if routing == "recommend" and recommendations:
            response_body["recommendations"] = [int(r) for r in recommendations if str(r).isdigit()]

        return Response(response_body, status=status.HTTP_200_OK)