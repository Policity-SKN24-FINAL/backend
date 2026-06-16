from django.urls import path
from . import views

urlpatterns = [
    # Regions
    path("regions/",                      views.RegionListCreateView.as_view(),      name="region-list"),
    path("regions/<int:region_id>/",      views.RegionDetailView.as_view(),          name="region-detail"),
    # Categories
    path("categories/",                   views.CategoryListCreateView.as_view(),    name="category-list"),
    path("categories/<int:category_id>/", views.CategoryDetailView.as_view(),        name="category-detail"),
    # Users
    path("",                              views.UserListCreateView.as_view(),         name="user-list"),
    path("<int:user_id>/",                views.UserDetailView.as_view(),             name="user-detail"),
    path("<int:user_id>/password/",       views.ChangePasswordView.as_view(),         name="user-change-password"),
    path("<int:user_id>/withdraw/",       views.WithdrawView.as_view(),               name="user-withdraw"),
    # User Interests
    path("<int:user_id>/interests/",      views.UserInterestListCreateView.as_view(), name="user-interest-list"),
    path("interests/<int:interest_id>/",  views.UserInterestDetailView.as_view(),     name="user-interest-detail"),
]