from django.contrib import admin
from django.urls import path

from . import views


# URL configuration for the auctions app. Defines URL patterns for app views. Specifically, it includes routes for the index page, login, logout, register, listing details, create listing, watchlist, delete listing, close listing, categories, category listings, and user profile.
# # Each URL pattern is associated with a specific view function in the views module.
app_name = "auctions"
urlpatterns = [
    path('admin/', admin.site.urls),
    path("", views.index, name="index"),
    path("login", views.login_view, name="login"),
    path("logout", views.logout_view, name="logout"),
    path("register", views.register, name="register"),
    path("listing/<int:auction_id>/<str:auction_title>",
         views.listing, name="listing"),
    path("create_listing", views.create_listing, name="create_listing"),
    path("watchlist", views.watchlist, name="watchlist"),
    path("delete_listing/<int:auction_id>",
         views.delete_listing, name="delete_listing"),
    path("close_listing/<int:auction_id>",
         views.close_listing, name="close_listing"),
    path("categories", views.categories, name="categories"),
    path("categories/<str:category>",
         views.category_listings, name="category"),
    path("user/<str:username>", views.profile, name="profile")
]
