from django.urls import path
from .views import (
    InfoCardListView,
    InfoCardDetailView,
    InfoCardBulkListView,
    BookmarkListCreateView,
    BookmarkDeleteView,
    card_map_page
)

urlpatterns = [
    # 템플릿 페이지
    path("", card_map_page),

    # API
    path("api/", InfoCardListView.as_view()),
    path("api/<int:card_id>/", InfoCardDetailView.as_view()),
    path("api/bulk/", InfoCardBulkListView.as_view()),

    # 북마크
    path("bookmarks/user/<int:user_id>/", BookmarkListCreateView.as_view()),
    path("bookmarks/user/<int:user_id>/card/<int:card_id>/", BookmarkDeleteView.as_view()),
]