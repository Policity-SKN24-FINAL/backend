from django.urls import path
from .views import InfoCardListCreateView, InfoCardDetailView, BookmarkListCreateView, BookmarkDeleteView

urlpatterns = [
    path("",                                                     InfoCardListCreateView.as_view()),
    path("<int:card_id>/",                                       InfoCardDetailView.as_view()),
    path("bookmarks/user/<int:user_id>/",                        BookmarkListCreateView.as_view()),
    path("bookmarks/user/<int:user_id>/card/<int:card_id>/",     BookmarkDeleteView.as_view()),
]
