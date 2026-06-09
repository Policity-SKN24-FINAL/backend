from django.urls import path
from .views import (
    InfoCardListView,
    InfoCardDetailView,
    InfoCardBulkListView,
    BookmarkListCreateView,
    BookmarkDeleteView,
)

urlpatterns = [
    # 카드
    path("",                          InfoCardListView.as_view(),      name="card-list"),
    path("<int:card_id>/",            InfoCardDetailView.as_view(),    name="card-detail"),
    path("bulk/",                     InfoCardBulkListView.as_view(),  name="card-bulk"),

    # 북마크
    path("bookmarks/<int:user_id>/",                       BookmarkListCreateView.as_view(), name="bookmark-list"),
    path("bookmarks/<int:user_id>/cards/<int:card_id>/",   BookmarkDeleteView.as_view(),     name="bookmark-delete"),
]
