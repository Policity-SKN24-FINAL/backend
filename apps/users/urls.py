from django.urls import path
from . import views

urlpatterns = [

    # ── Regions ───────────────────────────────────────────────────────────────
    path("regions/",                      views.RegionListCreateView.as_view(),      name="region-list"),
    path("regions/<int:region_id>/",      views.RegionDetailView.as_view(),          name="region-detail"),

    # ── Categories ────────────────────────────────────────────────────────────
    path("categories/",                   views.CategoryListCreateView.as_view(),    name="category-list"),
    path("categories/<int:category_id>/", views.CategoryDetailView.as_view(),        name="category-detail"),

    # ── Users ─────────────────────────────────────────────────────────────────
    path("",                              views.UserListCreateView.as_view(),         name="user-list"),
    path("<int:user_id>/",                views.UserDetailView.as_view(),             name="user-detail"),
    path("<int:user_id>/password/",       views.ChangePasswordView.as_view(),         name="user-change-password"),
    path("<int:user_id>/withdraw/",       views.WithdrawView.as_view(),               name="user-withdraw"),

    # ── User Interests ────────────────────────────────────────────────────────
    path("<int:user_id>/interests/",      views.UserInterestListCreateView.as_view(), name="user-interest-list"),
    path("interests/<int:interest_id>/",  views.UserInterestDetailView.as_view(),     name="user-interest-detail"),

    # ── Cards ─────────────────────────────────────────────────────────────────
    path("cards/",                                          views.InfoCardListView.as_view(),      name="card-list"),
    path("cards/<int:card_id>/",                            views.InfoCardDetailView.as_view(),    name="card-detail"),
    path("cards/bulk/",                                     views.InfoCardBulkListView.as_view(),  name="card-bulk"),
    path("cards/bookmarks/<int:user_id>/",                  views.BookmarkListCreateView.as_view(), name="bookmark-list"),
    path("cards/bookmarks/<int:user_id>/cards/<int:card_id>/", views.BookmarkDeleteView.as_view(), name="bookmark-delete"),

    # ── Chatbots ──────────────────────────────────────────────────────────────
    path("chatbots/recommendations/",            views.RecommendationsView.as_view(),     name="chatbot-recommendations"),
    path("chatbots/chat/",                       views.ChatView.as_view(),                name="chatbot-chat"),
    path("chatbots/sessions/",                   views.ChatSessionListView.as_view(),     name="chatbot-session-list"),
    path("chatbots/sessions/<int:session_id>/",  views.ChatSessionDeleteView.as_view(),   name="chatbot-session-delete"),
    path("chatbots/test/",                       views.chatbot_test,                      name="chatbot-test"),

    # ── Debates ───────────────────────────────────────────────────────────────
    path("debates/test/",                                       views.test_page,                         name="debate-test"),
    path("debates/",                                            views.DebateStartView.as_view(),          name="debate-start"),
    path("debates/history/",                                    views.DebateHistoryView.as_view(),        name="debate-history"),
    path("debates/<int:debate_session_id>/",                    views.DebateDetailView.as_view(),         name="debate-detail"),
    path("debates/<int:debate_session_id>/delete/",             views.DebateSessionDeleteView.as_view(),  name="debate-delete"),
    path("debates/<int:debate_session_id>/stream/",             views.DebateStreamView.as_view(),         name="debate-stream"),
    path("debates/<int:debate_session_id>/input/",              views.DebateInputView.as_view(),          name="debate-input"),
    path("debates/<int:debate_session_id>/action/",             views.DebateActionView.as_view(),         name="debate-action"),
    path("debates/<int:debate_session_id>/messages/",           views.DebateMessageCallbackView.as_view(), name="debate-messages-callback"),
    path("debates/<int:debate_session_id>/question/",           views.DebateQuestionView.as_view(),       name="debate-question"),

    # ── 회원가입 / 이메일 인증
    path("signup/",              views.SignupView.as_view(),          name="signup"),
    path("email/send-code/",     views.SendEmailCodeView.as_view(),   name="email-send-code"),
    path("email/verify-code/",   views.VerifyEmailCodeView.as_view(), name="email-verify-code"),
    path("login/", views.LoginView.as_view(), name="login"),
    path("password/send-code/",   views.SendPasswordFindCodeView.as_view(),   name="password-send-code"),
    path("password/verify-code/", views.VerifyPasswordFindCodeView.as_view(),  name="password-verify-code"),
    path("password/reset/",       views.PasswordResetView.as_view(),           name="password-reset"),
]

