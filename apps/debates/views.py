"""
apps/debates/views.py
"""
import json
import logging
import os

import httpx
from django.http import JsonResponse, StreamingHttpResponse
from django.shortcuts import render
from django.views import View
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator

from apps.cards.models import InfoCard
from apps.users.models import User

from .models import DebateMessage, DebateSession
from .serializers import (
    DebateStartRequestSerializer,
    MessageCallbackSerializer,
    UserActionSerializer,
    UserInputSerializer,
)

logger = logging.getLogger(__name__)

AI_AGENT_URL = os.getenv("AI_AGENT_URL", "http://localhost:8001")

STAGE_TO_ROUND = {
    "position":  "1",
    "pro_round": "2",
    "con_round": "3",
    "summary":   "4",
    "done":      "4",
}

PARTICIPANT_TO_ROLE = {
    "pro":    "AI",
    "con":    "AI",
    "user":   "USER",
    "system": "AI",
}


def _ai_agent_msg_type(participant: str, msg_type: str) -> str:
    if msg_type == "question_ans":
        return "ANSWER"
    if participant == "user":
        return "QUESTION"
    if participant == "pro":
        return "PRO"
    if participant == "con":
        return "CON"
    return "PRO"


def _json_body(request):
    try:
        return json.loads(request.body)
    except Exception:
        return {}


# ── 토론 세션 시작 ─────────────────────────────────────────────────────────

@method_decorator(csrf_exempt, name="dispatch")
class DebateStartView(View):
    def post(self, request):
        data = _json_body(request)
        serializer = DebateStartRequestSerializer(data=data)
        if not serializer.is_valid():
            return JsonResponse(serializer.errors, status=400)

        vd = serializer.validated_data

        try:
            card = InfoCard.objects.only(
                "card_id", "card_title", "summary", "core_content"
            ).get(card_id=vd["card_id"])
        except InfoCard.DoesNotExist:
            return JsonResponse({"error": "카드를 찾을 수 없습니다."}, status=404)

        user_id = data.get("user_id", 1)
        try:
            user = User.objects.get(user_id=user_id)
        except User.DoesNotExist:
            return JsonResponse({"error": "사용자를 찾을 수 없습니다."}, status=404)

        session = DebateSession.objects.create(
            card=card, user=user, current_round="1"
        )

        policy_card = {
            "id":             card.card_id,
            "title":          card.card_title,
            "summary_points": [card.summary],
            "background":     card.core_content,
        }

        payload = {
            "action":            "create",
            "policy_card":       policy_card,
            "mode":              vd["mode"],
            "difficulty":        vd.get("difficulty", "hard"),
            "user_stance":       vd.get("user_stance"),
        }

        try:
            with httpx.Client(timeout=30) as client:
                resp = client.post(
                    f"{AI_AGENT_URL}/debate/sessions/{session.debate_session_id}",
                    json=payload,
                )
                resp.raise_for_status()
        except httpx.HTTPError as e:
            session.delete()
            logger.error(f"ai_agent 세션 생성 실패: {e}")
            return JsonResponse({"error": "AI 서버 연결 실패"}, status=503)

        return JsonResponse({"debate_session_id": session.debate_session_id}, status=201)


# ── 세션 조회 ─────────────────────────────────────────────────────────────

@method_decorator(csrf_exempt, name="dispatch")
class DebateDetailView(View):
    def get(self, request, debate_session_id):
        try:
            session = DebateSession.objects.get(debate_session_id=debate_session_id)
        except DebateSession.DoesNotExist:
            return JsonResponse({"error": "세션을 찾을 수 없습니다."}, status=404)

        messages = list(session.messages.values(
            "debate_msg_id", "role", "content", "message_type", "created_at"
        ))
        return JsonResponse({
            "debate_session_id": session.debate_session_id,
            "card_id":           session.card_id,
            "user_id":           session.user_id,
            "current_round":     session.current_round,
            "messages":          messages,
        })


# ── SSE 스트리밍 relay ────────────────────────────────────────────────────

@method_decorator(csrf_exempt, name="dispatch")
class DebateStreamView(View):
    def get(self, request, debate_session_id):
        try:
            session = DebateSession.objects.get(debate_session_id=debate_session_id)
        except DebateSession.DoesNotExist:
            return JsonResponse({"error": "세션을 찾을 수 없습니다."}, status=404)

        def event_generator():
            try:
                with httpx.Client(timeout=300) as client:
                    with client.stream(
                        "GET",
                        f"{AI_AGENT_URL}/debate/sessions/{debate_session_id}/stream",
                    ) as ai_resp:
                        for line in ai_resp.iter_lines():
                            if not line:
                                yield "\n"
                                continue

                            if line.startswith("data:"):
                                raw = line[5:].strip()
                                try:
                                    event_data = json.loads(raw)
                                    event_type = event_data.get("type", "")

                                    if event_type == "message":
                                        participant  = event_data.get("participant", "")
                                        msg_type_raw = event_data.get("msg_type", "")
                                        content      = event_data.get("content", "")
                                        if content:
                                            DebateMessage.objects.create(
                                                debate_session=session,
                                                role=PARTICIPANT_TO_ROLE.get(participant, "AI"),
                                                content=content,
                                                message_type=_ai_agent_msg_type(participant, msg_type_raw),
                                            )

                                    elif event_type == "round_update":
                                        new_round = STAGE_TO_ROUND.get(
                                            event_data.get("stage", ""), session.current_round
                                        )
                                        if new_round != session.current_round:
                                            session.current_round = new_round
                                            session.save(update_fields=["current_round"])

                                except json.JSONDecodeError:
                                    pass

                                yield f"data: {raw}\n\n"
                            else:
                                yield f"{line}\n"

            except httpx.HTTPError as e:
                logger.error(f"SSE relay 오류 (session={debate_session_id}): {e}")
                yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"

        response = StreamingHttpResponse(event_generator(), content_type="text/event-stream")
        response["Cache-Control"]               = "no-cache"
        response["X-Accel-Buffering"]           = "no"
        response["Access-Control-Allow-Origin"] = "*"
        return response


# ── 사용자 발언 입력 ──────────────────────────────────────────────────────

@method_decorator(csrf_exempt, name="dispatch")
class DebateInputView(View):
    def post(self, request, debate_session_id):
        serializer = UserInputSerializer(data=_json_body(request))
        if not serializer.is_valid():
            return JsonResponse(serializer.errors, status=400)

        try:
            DebateSession.objects.get(debate_session_id=debate_session_id)
        except DebateSession.DoesNotExist:
            return JsonResponse({"error": "세션을 찾을 수 없습니다."}, status=404)

        try:
            with httpx.Client(timeout=30) as client:
                resp = client.post(
                    f"{AI_AGENT_URL}/debate/sessions/{debate_session_id}",
                    json={"action": "input", "user_input": serializer.validated_data["user_input"]},
                )
                resp.raise_for_status()
                result = resp.json()
        except httpx.HTTPError as e:
            logger.error(f"ai_agent input 전달 실패: {e}")
            return JsonResponse({"error": "AI 서버 연결 실패"}, status=503)

        return JsonResponse(result)


# ── 사용자 선택 ───────────────────────────────────────────────────────────

@method_decorator(csrf_exempt, name="dispatch")
class DebateActionView(View):
    def post(self, request, debate_session_id):
        serializer = UserActionSerializer(data=_json_body(request))
        if not serializer.is_valid():
            return JsonResponse(serializer.errors, status=400)

        try:
            DebateSession.objects.get(debate_session_id=debate_session_id)
        except DebateSession.DoesNotExist:
            return JsonResponse({"error": "세션을 찾을 수 없습니다."}, status=404)

        vd = serializer.validated_data
        try:
            with httpx.Client(timeout=30) as client:
                resp = client.post(
                    f"{AI_AGENT_URL}/debate/sessions/{debate_session_id}",
                    json={"action": "choice", "user_action": vd["user_action"], "question_target": vd.get("question_target")},
                )
                resp.raise_for_status()
        except httpx.HTTPError as e:
            logger.error(f"ai_agent action 전달 실패: {e}")
            return JsonResponse({"error": "AI 서버 연결 실패"}, status=503)

        return JsonResponse({"ok": True})


# ── 질문 처리 (AI vs AI) ─────────────────────────────────────────────────────

@method_decorator(csrf_exempt, name="dispatch")
class DebateQuestionView(View):
    def post(self, request, debate_session_id):
        data = _json_body(request)
        try:
            session = DebateSession.objects.get(debate_session_id=debate_session_id)
        except DebateSession.DoesNotExist:
            return JsonResponse({"error": "세션을 찾을 수 없습니다."}, status=404)

        try:
            with httpx.Client(timeout=120) as client:
                resp = client.post(
                    f"{AI_AGENT_URL}/debate/sessions/{debate_session_id}",
                    json={"action": "question",
                          "user_input": data.get("user_input", ""),
                          "question_target": data.get("question_target", "pro")},
                )
                resp.raise_for_status()
                result = resp.json()
        except httpx.HTTPError as e:
            logger.error(f"ai_agent question 전달 실패: {e}")
            return JsonResponse({"error": "AI 서버 연결 실패"}, status=503)

        # 질문(USER) + 답변(AI) DB 저장
        DebateMessage.objects.create(
            debate_session=session, role="USER",
            content=data.get("user_input", ""), message_type="QUESTION",
        )
        DebateMessage.objects.create(
            debate_session=session, role="AI",
            content=result.get("content", ""),
            message_type="PRO" if result.get("participant") == "pro" else "CON",
        )
        return JsonResponse(result)


# ── ai_agent 콜백 ─────────────────────────────────────────────────────────

@method_decorator(csrf_exempt, name="dispatch")
class DebateMessageCallbackView(View):
    def post(self, request, debate_session_id):
        serializer = MessageCallbackSerializer(data=_json_body(request))
        if not serializer.is_valid():
            return JsonResponse(serializer.errors, status=400)

        try:
            session = DebateSession.objects.get(debate_session_id=debate_session_id)
        except DebateSession.DoesNotExist:
            return JsonResponse({"error": "세션을 찾을 수 없습니다."}, status=404)

        vd = serializer.validated_data
        DebateMessage.objects.create(
            debate_session=session,
            role=vd["role"],
            content=vd["content"],
            message_type=vd["message_type"],
        )
        return JsonResponse({"ok": True}, status=201)


# ── 테스트 페이지 ─────────────────────────────────────────────────────────────

def test_page(request):
    return render(request, "debates/test.html")
"""
apps/debates/views.py
"""
import json
import logging
import os

import httpx
from django.http import JsonResponse, StreamingHttpResponse
from django.shortcuts import render
from django.views import View
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator

from apps.cards.models import InfoCard
from apps.users.models import User

from .models import DebateMessage, DebateSession
from .serializers import (
    DebateStartRequestSerializer,
    MessageCallbackSerializer,
    UserActionSerializer,
    UserInputSerializer,
)

logger = logging.getLogger(__name__)

AI_AGENT_URL = os.getenv("AI_AGENT_URL", "http://localhost:8001")

STAGE_TO_ROUND = {
    "position":  "1",
    "pro_round": "2",
    "con_round": "3",
    "summary":   "4",
    "done":      "4",
}

PARTICIPANT_TO_ROLE = {
    "pro":    "AI",
    "con":    "AI",
    "user":   "USER",
    "system": "AI",
}


def _ai_agent_msg_type(participant: str, msg_type: str) -> str:
    if msg_type == "question_ans":
        return "ANSWER"
    if participant == "user":
        return "QUESTION"
    if participant == "pro":
        return "PRO"
    if participant == "con":
        return "CON"
    return "PRO"


def _json_body(request):
    try:
        return json.loads(request.body)
    except Exception:
        return {}


# ── 토론 세션 시작 ─────────────────────────────────────────────────────────

@method_decorator(csrf_exempt, name="dispatch")
class DebateStartView(View):
    def post(self, request):
        data = _json_body(request)
        serializer = DebateStartRequestSerializer(data=data)
        if not serializer.is_valid():
            return JsonResponse(serializer.errors, status=400)

        vd = serializer.validated_data

        try:
            card = InfoCard.objects.only(
                "card_id", "card_title", "summary", "core_content"
            ).get(card_id=vd["card_id"])
        except InfoCard.DoesNotExist:
            return JsonResponse({"error": "카드를 찾을 수 없습니다."}, status=404)

        user_id = data.get("user_id", 1)
        try:
            user = User.objects.get(user_id=user_id)
        except User.DoesNotExist:
            return JsonResponse({"error": "사용자를 찾을 수 없습니다."}, status=404)

        session = DebateSession.objects.create(
            card=card, user=user, current_round="1"
        )

        policy_card = {
            "id":             card.card_id,
            "title":          card.card_title,
            "summary_points": [card.summary],
            "background":     card.core_content,
        }

        payload = {
            "action":            "create",
            "policy_card":       policy_card,
            "mode":              vd["mode"],
            "difficulty":        vd.get("difficulty", "hard"),
            "user_stance":       vd.get("user_stance"),
        }

        try:
            with httpx.Client(timeout=30) as client:
                resp = client.post(
                    f"{AI_AGENT_URL}/debate/sessions/{session.debate_session_id}",
                    json=payload,
                )
                resp.raise_for_status()
        except httpx.HTTPError as e:
            session.delete()
            logger.error(f"ai_agent 세션 생성 실패: {e}")
            return JsonResponse({"error": "AI 서버 연결 실패"}, status=503)

        return JsonResponse({"debate_session_id": session.debate_session_id}, status=201)


# ── 세션 조회 ─────────────────────────────────────────────────────────────

@method_decorator(csrf_exempt, name="dispatch")
class DebateDetailView(View):
    def get(self, request, debate_session_id):
        try:
            session = DebateSession.objects.get(debate_session_id=debate_session_id)
        except DebateSession.DoesNotExist:
            return JsonResponse({"error": "세션을 찾을 수 없습니다."}, status=404)

        messages = list(session.messages.values(
            "debate_msg_id", "role", "content", "message_type", "created_at"
        ))
        return JsonResponse({
            "debate_session_id": session.debate_session_id,
            "card_id":           session.card_id,
            "user_id":           session.user_id,
            "current_round":     session.current_round,
            "messages":          messages,
        })


# ── SSE 스트리밍 relay ────────────────────────────────────────────────────

@method_decorator(csrf_exempt, name="dispatch")
class DebateStreamView(View):
    def get(self, request, debate_session_id):
        try:
            session = DebateSession.objects.get(debate_session_id=debate_session_id)
        except DebateSession.DoesNotExist:
            return JsonResponse({"error": "세션을 찾을 수 없습니다."}, status=404)

        def event_generator():
            try:
                with httpx.Client(timeout=300) as client:
                    with client.stream(
                        "GET",
                        f"{AI_AGENT_URL}/debate/sessions/{debate_session_id}/stream",
                    ) as ai_resp:
                        for line in ai_resp.iter_lines():
                            if not line:
                                yield "\n"
                                continue

                            if line.startswith("data:"):
                                raw = line[5:].strip()
                                try:
                                    event_data = json.loads(raw)
                                    event_type = event_data.get("type", "")

                                    if event_type == "message":
                                        participant  = event_data.get("participant", "")
                                        msg_type_raw = event_data.get("msg_type", "")
                                        content      = event_data.get("content", "")
                                        if content:
                                            DebateMessage.objects.create(
                                                debate_session=session,
                                                role=PARTICIPANT_TO_ROLE.get(participant, "AI"),
                                                content=content,
                                                message_type=_ai_agent_msg_type(participant, msg_type_raw),
                                            )

                                    elif event_type == "round_update":
                                        new_round = STAGE_TO_ROUND.get(
                                            event_data.get("stage", ""), session.current_round
                                        )
                                        if new_round != session.current_round:
                                            session.current_round = new_round
                                            session.save(update_fields=["current_round"])

                                except json.JSONDecodeError:
                                    pass

                                yield f"data: {raw}\n\n"
                            else:
                                yield f"{line}\n"

            except httpx.HTTPError as e:
                logger.error(f"SSE relay 오류 (session={debate_session_id}): {e}")
                yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"

        response = StreamingHttpResponse(event_generator(), content_type="text/event-stream")
        response["Cache-Control"]               = "no-cache"
        response["X-Accel-Buffering"]           = "no"
        response["Access-Control-Allow-Origin"] = "*"
        return response


# ── 사용자 발언 입력 ──────────────────────────────────────────────────────

@method_decorator(csrf_exempt, name="dispatch")
class DebateInputView(View):
    def post(self, request, debate_session_id):
        serializer = UserInputSerializer(data=_json_body(request))
        if not serializer.is_valid():
            return JsonResponse(serializer.errors, status=400)

        try:
            DebateSession.objects.get(debate_session_id=debate_session_id)
        except DebateSession.DoesNotExist:
            return JsonResponse({"error": "세션을 찾을 수 없습니다."}, status=404)

        try:
            with httpx.Client(timeout=30) as client:
                resp = client.post(
                    f"{AI_AGENT_URL}/debate/sessions/{debate_session_id}",
                    json={"action": "input", "user_input": serializer.validated_data["user_input"]},
                )
                resp.raise_for_status()
                result = resp.json()
        except httpx.HTTPError as e:
            logger.error(f"ai_agent input 전달 실패: {e}")
            return JsonResponse({"error": "AI 서버 연결 실패"}, status=503)

        return JsonResponse(result)


# ── 사용자 선택 ───────────────────────────────────────────────────────────

@method_decorator(csrf_exempt, name="dispatch")
class DebateActionView(View):
    def post(self, request, debate_session_id):
        serializer = UserActionSerializer(data=_json_body(request))
        if not serializer.is_valid():
            return JsonResponse(serializer.errors, status=400)

        try:
            DebateSession.objects.get(debate_session_id=debate_session_id)
        except DebateSession.DoesNotExist:
            return JsonResponse({"error": "세션을 찾을 수 없습니다."}, status=404)

        vd = serializer.validated_data
        try:
            with httpx.Client(timeout=30) as client:
                resp = client.post(
                    f"{AI_AGENT_URL}/debate/sessions/{debate_session_id}",
                    json={"action": "choice", "user_action": vd["user_action"], "question_target": vd.get("question_target")},
                )
                resp.raise_for_status()
        except httpx.HTTPError as e:
            logger.error(f"ai_agent action 전달 실패: {e}")
            return JsonResponse({"error": "AI 서버 연결 실패"}, status=503)

        return JsonResponse({"ok": True})


# ── 질문 처리 (AI vs AI) ─────────────────────────────────────────────────────

@method_decorator(csrf_exempt, name="dispatch")
class DebateQuestionView(View):
    def post(self, request, debate_session_id):
        data = _json_body(request)
        try:
            session = DebateSession.objects.get(debate_session_id=debate_session_id)
        except DebateSession.DoesNotExist:
            return JsonResponse({"error": "세션을 찾을 수 없습니다."}, status=404)

        try:
            with httpx.Client(timeout=120) as client:
                resp = client.post(
                    f"{AI_AGENT_URL}/debate/sessions/{debate_session_id}",
                    json={"action": "question",
                          "user_input": data.get("user_input", ""),
                          "question_target": data.get("question_target", "pro")},
                )
                resp.raise_for_status()
                result = resp.json()
        except httpx.HTTPError as e:
            logger.error(f"ai_agent question 전달 실패: {e}")
            return JsonResponse({"error": "AI 서버 연결 실패"}, status=503)

        # 질문(USER) + 답변(AI) DB 저장
        DebateMessage.objects.create(
            debate_session=session, role="USER",
            content=data.get("user_input", ""), message_type="QUESTION",
        )
        DebateMessage.objects.create(
            debate_session=session, role="AI",
            content=result.get("content", ""),
            message_type="PRO" if result.get("participant") == "pro" else "CON",
        )
        return JsonResponse(result)


# ── ai_agent 콜백 ─────────────────────────────────────────────────────────

@method_decorator(csrf_exempt, name="dispatch")
class DebateMessageCallbackView(View):
    def post(self, request, debate_session_id):
        serializer = MessageCallbackSerializer(data=_json_body(request))
        if not serializer.is_valid():
            return JsonResponse(serializer.errors, status=400)

        try:
            session = DebateSession.objects.get(debate_session_id=debate_session_id)
        except DebateSession.DoesNotExist:
            return JsonResponse({"error": "세션을 찾을 수 없습니다."}, status=404)

        vd = serializer.validated_data
        DebateMessage.objects.create(
            debate_session=session,
            role=vd["role"],
            content=vd["content"],
            message_type=vd["message_type"],
        )
        return JsonResponse({"ok": True}, status=201)


# ── 테스트 페이지 ─────────────────────────────────────────────────────────────

def test_page(request):
    return render(request, "debates/test.html")


# ── 토론 히스토리 목록 / 삭제 ─────────────────────────────────────────────────

@method_decorator(csrf_exempt, name="dispatch")
class DebateHistoryView(View):
    """
    GET /api/debates/history/?user_id=<id>
    유저의 토론 세션 목록 반환 (최신순)
    """
    def get(self, request):
        user_id = request.GET.get("user_id")
        if not user_id:
            return JsonResponse({"error": "user_id가 필요합니다."}, status=400)

        sessions = (
            DebateSession.objects
            .select_related("card")
            .filter(user_id=user_id)
            .order_by("-created_at")
        )

        data = []
        for s in sessions:
            # 토론 완료 여부: current_round가 '4'면 완료
            is_done = s.current_round == "4"

            # 참여자 정보 (USER vs AI 캐릭터)
            # PRO/CON 메시지에서 AI 참여자 파악
            pro_msg = s.messages.filter(message_type="PRO").first()
            con_msg = s.messages.filter(message_type="CON").first()

            data.append({
                "debate_session_id": s.debate_session_id,
                "card_id":           s.card_id,
                "card_title":        s.card.card_title,
                "debate_topic":      s.card.debate_topic or s.card.card_title,
                "current_round":     s.current_round,
                "is_done":           is_done,
                "created_at":        s.created_at.isoformat(),
            })

        return JsonResponse({"sessions": data})


@method_decorator(csrf_exempt, name="dispatch")
class DebateSessionDeleteView(View):
    """
    DELETE /api/debates/<debate_session_id>/delete/
    토론 세션 삭제
    """
    def delete(self, request, debate_session_id):
        try:
            session = DebateSession.objects.get(debate_session_id=debate_session_id)
        except DebateSession.DoesNotExist:
            return JsonResponse({"error": "세션을 찾을 수 없습니다."}, status=404)

        session.delete()
        return JsonResponse({"ok": True})