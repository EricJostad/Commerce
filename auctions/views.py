from django import forms
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError
from django.http import HttpResponse, HttpResponseRedirect, request
from django.shortcuts import render, get_object_or_404
from django.urls import reverse

from .models import User, Auction, Bid, ClosedAuction, Comment, Watchlist
from .forms import AuctionForm, BidForm, CommentForm
from .util import CATEGORIES


# Index view that displays all active auctions. It retrieves all active auctions from the database, along with their highest bids, and renders them in the index template.
def index(request):
    auctions = Auction.objects.filter(is_active=True).order_by('-created_at')
    for auction in auctions:
        highest_bid = Bid.objects.filter(
            auction=auction).order_by('-bid_amount').first()
        auction.highest_bid = highest_bid
    return render(request, "auctions/index.html", {
        "auctions": auctions,
    })


# Login view that handles user authentication. It processes POST requests to authenticate users based on their username and password, and redirects them to the index page upon successful login. If authentication fails, it displays an error message.
# For GET requests, it simply renders the login template.
def login_view(request):
    if request.method == "POST":

        # Attempt to sign user in
        username = request.POST["username"]
        password = request.POST["password"]
        user = authenticate(request, username=username, password=password)

        # Check if authentication successful
        if user is not None:
            login(request, user)
            return HttpResponseRedirect(reverse("auctions:index"))
        else:
            return render(request, "auctions/login.html", {
                "message": "Invalid username and/or password."
            })
    else:
        return render(request, "auctions/login.html")


# Logout view that logs out the currently authenticated user and redirects them to the index page.
@login_required
def logout_view(request):
    logout(request)
    return HttpResponseRedirect(reverse("auctions:index"))


# Register view that handles user registration. It processes POST requests to create a new user account based on the provided username, email, and password. It ensures that the password and confirmation match, and checks for username uniqueness.
# Upon successful registration, it logs in the new user and redirects them to the index page. If there are any errors, it displays appropriate error messages.
def register(request):
    if request.method == "POST":
        username = request.POST["username"]
        email = request.POST["email"]

        # Ensure password matches confirmation
        password = request.POST["password"]
        confirmation = request.POST["confirmation"]
        if password != confirmation:
            return render(request, "auctions/register.html", {
                "message": "Passwords must match."
            })

        # Attempt to create new user
        try:
            user = User.objects.create_user(username, email, password)
            user.save()
        except IntegrityError:
            return render(request, "auctions/register.html", {
                "message": "Username already taken."
            })
        login(request, user)
        return HttpResponseRedirect(reverse("auctions:index"))
    else:
        return render(request, "auctions/register.html")


# Listing view that displays the details of a specific auction listing. It retrieves the auction, its comments, and the highest bid, and renders them in the listing template.
# It also handles POST requests for placing bids and adding comments, validating the input and saving them to the database if valid.
def listing(request, auction_id, auction_title):
    auction = Auction.objects.get(pk=auction_id)
    comments = Comment.objects.filter(auction=auction)
    highest_bid = Bid.objects.filter(
        auction=auction).order_by('-bid_amount').first()
    bid_form = BidForm()
    comment_form = CommentForm()
    if request.method == "POST":
        bid_form = BidForm(request.POST)
        comment_form = CommentForm(request.POST)
        if bid_form.is_valid():
            bid_amount = bid_form.cleaned_data["bid_amount"]
            if highest_bid and bid_amount <= highest_bid.bid_amount:
                bid_form.add_error(
                    "bid_amount", "Your bid must be higher than the current highest bid.")
            elif bid_amount < auction.starting_bid:
                bid_form.add_error(
                    "bid_amount", "Your bid must be at least the starting bid amount.")
            else:
                bid = bid_form.save(commit=False)
                bid.user = request.user
                bid.auction = auction
                bid.save()
                return HttpResponseRedirect(reverse("auctions:listing", args=[auction_id, auction_title]))
        if comment_form.is_valid():
            if comment_form.cleaned_data["content"].strip() == "":
                comment_form.add_error(
                    "content", "Comment cannot be blank.")
            elif len(comment_form.cleaned_data["content"]) > 500:
                comment_form.add_error(
                    "content", "Comment cannot exceed 500 characters.")
            else:
                comment = comment_form.save(commit=False)
                comment.user = request.user
                comment.auction = auction
                comment.save()
                return HttpResponseRedirect(reverse("auctions:listing", args=[auction_id, auction_title]))
    if request.user.is_authenticated:
        is_watching = Watchlist.objects.filter(
            user=request.user, auction=auction).exists()
    else:
        is_watching = False
    return render(request, "auctions/listing.html", {
        "auction": auction,
        "auction_title": auction_title,
        "is_watching": is_watching,
        "bid_form": bid_form,
        "comment_form": comment_form,
        "comments": comments,
        "highest_bid": highest_bid
    })


# Create listing view that allows authenticated users to create new auction listings. It displays a form for entering auction details and handles form submission, saving the new auction to the database if the form is valid.
@login_required
def create_listing(request):
    form = AuctionForm()
    if request.method == "POST":
        form = AuctionForm(request.POST)
        if form.is_valid():
            auction = form.save(commit=False)
            auction.user = request.user
            auction.category = request.POST.get("category")
            auction.save()
            return HttpResponseRedirect(reverse("auctions:index"))
    return render(request, "auctions/create_listing.html", {
        "form": form,
        "categories": CATEGORIES
    })


# Close listing view that allows users to close their own auction listings. It retrieves the highest bid for the specified auction, creates a ClosedAuction entry if there is a winner, and marks the auction as inactive. Finally, it redirects the user to the index page.
@login_required
def close_listing(request, auction_id):
    listing_winner = Bid.objects.filter(
        auction=auction_id).order_by('-bid_amount').first()
    if listing_winner:
        closed_auction = ClosedAuction(
            auction=Auction.objects.get(pk=auction_id),
            winner=listing_winner.user,
            winning_bid=listing_winner.bid_amount
        )
        closed_auction.save()
    auction = Auction.objects.get(pk=auction_id)
    auction.is_active = False
    auction.save()
    return HttpResponseRedirect(reverse("auctions:index"))


# Delete listing view that allows users to delete their own auction listings, if the listing has not been closed. It retrieves the specified auction by its ID and deletes it from the database, then redirects the user to the index page.
# It is noted that this functionality can be improved in the future by adding a confirmation step before deletion to prevent accidental deletions, or by allowing deletion of closed listing without any bids(i.e. no winner).
@login_required
def delete_listing(request, auction_id):
    auction = Auction.objects.get(pk=auction_id)
    if auction.user == request.user and auction.is_active:
        auction.delete()
    return HttpResponseRedirect(reverse("auctions:index"))


# Watchlist view that allows users to manage their watchlist. It handles adding and removing auctions from the user's watchlist based on POST requests, and displays the current watchlist for the authenticated user.
@login_required
def watchlist(request):
    add_item = request.POST.get("add")
    remove_item = request.POST.get("remove")
    if request.method == "POST":
        if add_item:
            auction = Auction.objects.get(pk=add_item)
            watchlist_entry = Watchlist(user=request.user, auction=auction)
            watchlist_entry.save()
        elif remove_item:
            auction = Auction.objects.get(pk=remove_item)
            Watchlist.objects.filter(
                user=request.user, auction=auction).delete()
    watching = Watchlist.objects.filter(
        user=request.user).order_by('-auction__created_at')
    return render(request, "auctions/watchlist.html", {
        "watching": watching
    })


# Profile view that displays a user's profile, including their active auctions and won auctions. It retrieves the specified user by username and fetches their auctions and closed auctions, rendering them in the profile template.
def profile(request, username):
    profile = get_object_or_404(User, username=username)
    auctions = Auction.objects.filter(
        user=profile).order_by('-is_active', '-created_at')
    won_auctions = ClosedAuction.objects.filter(winner=profile)
    return render(request, "auctions/profile.html", {
        "profile": profile,
        "auctions": auctions,
        "won_auctions": won_auctions
    })


# Categories view that displays all available auction categories. It retrieves the list of categories from the util module and renders them in the categories template.
def categories(request):
    return render(request, "auctions/categories.html", {
        "categories": CATEGORIES
    })


# Category listings view that displays all auctions within a specific category. It retrieves the auctions for the specified category and renders them in the category template.
def category_listings(request, category):
    category_listings = Auction.objects.filter(
        category=category, is_active=True)
    return render(request, "auctions/category.html", {
        "category": category,
        "category_listings": category_listings
    })
