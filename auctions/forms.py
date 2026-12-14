from django import forms

from .models import Auction, Bid, Comment
from .util import CATEGORIES


# Custom forms for the auctions app, separated into its own file for cleaner organization. Includes AuctionForm, BidForm, and CommentForm. Each form is a ModelForm that corresponds to its respective model and includes custom labels and widgets for better user experience.
class AuctionForm(forms.ModelForm):
    class Meta:
        model = Auction
        fields = ["title", "description",
                  "starting_bid", "image_url"]
        widgets = {
            "title": forms.TextInput(attrs={
                "class": "auction-input",
                "placeholder": "Enter auction title"
            }),
            "description": forms.Textarea(
                attrs={
                    "class": "auction-textarea",
                    "minlength": "20",
                    "maxlength": "1000",
                    "placeholder": "Enter auction description"
                }),
            "starting_bid": forms.NumberInput(
                attrs={
                    "class": "auction-input",
                    "min": "0.01",
                    "step": "0.01",
                    "placeholder": "Enter starting bid $"
                }),
            "image_url": forms.URLInput(
                attrs={
                    "class": "auction-input",
                    "placeholder": "Optional image URL here"
                })
        }


class BidForm(forms.ModelForm):
    class Meta:
        model = Bid
        fields = ["bid_amount"]
        labels = {
            "bid_amount": "",
        }
        widgets = {
            "bid_amount": forms.NumberInput(
                attrs={
                    "min": "0.01",
                    "step": "0.01",
                    "placeholder": "Enter your bid $"
                })
        }


class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ["content"]
        labels = {
            "content": "",
        }
        widgets = {
            "content": forms.Textarea(
                attrs={
                    "minlength": "1",
                    "maxlength": "500",
                    "placeholder": "Join the conversation..."})
        }
