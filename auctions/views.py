from django import forms
from django.contrib.auth import authenticate, login, logout
from django.db import IntegrityError
from django.http import HttpResponse, HttpResponseRedirect, request
from django.shortcuts import render, get_object_or_404
from django.urls import reverse

from .models import User, Auction, Bid, ClosedAuction, Comment, Watchlist
from .forms import AuctionForm, BidForm, CommentForm
from .util import CATEGORIES


def index(request):
    auctions = Auction.objects.filter(is_active=True)
    for auction in auctions:
        highest_bid = Bid.objects.filter(
            auction=auction).order_by('-bid_amount').first()
        auction.highest_bid = highest_bid
    return render(request, "auctions/index.html", {
        "auctions": auctions,
    })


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


def logout_view(request):
    logout(request)
    return HttpResponseRedirect(reverse("auctions:index"))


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


def delete_listing(request, auction_id):
    auction = Auction.objects.get(pk=auction_id)
    auction.delete()
    return HttpResponseRedirect(reverse("auctions:index"))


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
    watching = Watchlist.objects.filter(user=request.user)
    return render(request, "auctions/watchlist.html", {
        "watching": watching
    })


def profile(request, username):
    profile = get_object_or_404(User, username=username)
    open_auctions = Auction.objects.filter(user=profile, is_active=True)
    closed_auctions = Auction.objects.filter(user=profile, is_active=False)
    won_auctions = ClosedAuction.objects.filter(winner=profile)
    return render(request, "auctions/profile.html", {
        "profile": profile,
        "open_auctions": open_auctions,
        "closed_auctions": closed_auctions,
        "won_auctions": won_auctions
    })


def categories(request):
    return render(request, "auctions/categories.html", {
        "categories": CATEGORIES
    })


def category_listings(request, category):
    category_listings = Auction.objects.filter(category=category)
    return render(request, "auctions/category.html", {
        "category": category,
        "category_listings": category_listings
    })
