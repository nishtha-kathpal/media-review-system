import os
import argparse
from getpass import getpass

from app.user_service import UserService
from app.media_service import MediaService
from app.review_service import ReviewService
from app.bulk_review_service import BulkReviewService
from app.notification_service import NotificationService
from app.media_cache import MediaCache


def print_media(items):
    if not items:
        print("No media found.")
        return

    for item in items:
        print(
            f"ID: {item['media_id']} | "
            f"Type: {item['media_type']} | "
            f"Title: {item['title']} | "
            f"Genre: {item.get('genre') or '-'} | "
            f"Year: {item.get('year') or '-'}"
        )


def main():
    parser = argparse.ArgumentParser(
        description="CLI-based Media Review System"
    )

    # User management
    parser.add_argument(
        "--add-user",
        metavar="USERNAME",
        help="Register a new user"
    )
    parser.add_argument(
        "--list-users",
        action="store_true",
        help="Display all registered users"
    )
    parser.add_argument(
        "--show-user",
        type=int,
        metavar="USER_ID",
        help="Display details for a specific user"
    )

    # Media management
    parser.add_argument(
        "--add-media",
        nargs=2,
        metavar=("TYPE", "TITLE"),
        help="Add a movie, web show, or song"
    )
    parser.add_argument("--genre", help="Media genre")
    parser.add_argument("--year", type=int, help="Release year")
    parser.add_argument("--seasons", type=int, help="Number of seasons")
    parser.add_argument(
        "--duration",
        type=int,
        help="Duration in minutes"
    )
    parser.add_argument("--artist", help="Song artist")
    parser.add_argument(
        "--list",
        action="store_true",
        help="List all media"
    )
    parser.add_argument(
        "--search",
        metavar="TITLE",
        help="Search media by title"
    )

    # Review management
    parser.add_argument(
        "--review",
        nargs=3,
        metavar=("MEDIA_ID", "RATING", "COMMENT"),
        help="Submit a review for a media item"
    )
    parser.add_argument(
        "--user-id",
        type=int,
        default=int(os.getenv("MEDIA_REVIEW_USER_ID", "1")),
        help="User submitting the review (default: MEDIA_REVIEW_USER_ID or 1)"
    )
    parser.add_argument(
        "--show-reviews",
        type=int,
        metavar="MEDIA_ID",
        help="Show reviews for a media item"
    )
    parser.add_argument(
        "--top-rated",
        action="store_true",
        help="Show the highest-rated media items"
    )
    parser.add_argument(
        "--bulk-review",
        metavar="FILE_NAME",
        help="Import reviews from a CSV file"
    )
    parser.add_argument(
        "--recommend",
        type=int,
        metavar="USER_ID",
        help="Recommend highly rated media not yet reviewed by a user"
    )

    # Favorites and notifications
    parser.add_argument(
        "--favorite",
        type=int,
        metavar="MEDIA_ID",
        help="Subscribe to a media item's new reviews"
    )
    parser.add_argument(
        "--unfavorite",
        type=int,
        metavar="MEDIA_ID",
        help="Unsubscribe from a media item's new reviews"
    )
    parser.add_argument(
        "--notification",
        type=int,
        metavar="MEDIA_ID",
        help="Check unread notifications for a favorite media item"
    )

    # Redis cache management
    parser.add_argument(
        "--flush-cache",
        action="store_true",
        help="Clear this application's Redis cache"
    )

    args = parser.parse_args()

    # Show help only when explicitly requested or when no command is supplied.
    commands = [
        args.add_user,
        args.list_users,
        args.show_user is not None,
        args.add_media,
        args.list,
        args.search is not None,
        args.review,
        args.show_reviews is not None,
        args.top_rated,
        args.bulk_review,
        args.recommend is not None,
        args.favorite is not None,
        args.unfavorite is not None,
        args.notification is not None,
        args.flush_cache,
    ]

    if not any(commands):
        parser.print_help()
        return

    # Flush the cache without executing another command.
    if args.flush_cache:
        cache = MediaCache()
        cache.flush()
        return

    # User management
    if args.add_user:
        user_service = UserService()

        password = getpass("Enter password: ")
        confirm_password = getpass("Confirm password: ")

        if password != confirm_password:
            print("Error: Passwords do not match!")
            return

        try:
            user_id = user_service.create_user(
                args.add_user,
                password
            )

            print("User registered successfully!")
            print(f"User ID: {user_id}")
            print(f"Username: {args.add_user.strip()}")

        except ValueError as error:
            print(f"Error: {error}")

    elif args.list_users:
        user_service = UserService()

        try:
            users = user_service.list_users()

            if not users:
                print("No users registered yet!")
                return

            print("\nRegistered Users")
            print("-" * 55)
            print(f"{'ID':<8}{'Username':<22}{'Created At'}")
            print("-" * 55)

            for user in users:
                print(
                    f"{user['user_id']:<8}"
                    f"{user['username']:<22}"
                    f"{user['created_at']}"
                )

        except ValueError as error:
            print(f"Error: {error}")

    elif args.show_user is not None:
        user_service = UserService()

        try:
            user = user_service.get_user(args.show_user)

            if user is None:
                print(f"User ID {args.show_user} was not found!")
                return

            print("\nUser Details")
            print("-" * 30)
            print(f"ID:           {user['user_id']}")
            print(f"Username:     {user['username']}")
            print(f"Created At:   {user['created_at']}")

        except ValueError as error:
            print(f"Error: {error}")

    # Media management
    elif args.add_media:
        media_type, title = args.add_media
        media_service = MediaService()

        try:
            media_id = media_service.add_media(
                media_type=media_type,
                title=title,
                genre=args.genre,
                year=args.year,
                seasons=args.seasons,
                duration_minutes=args.duration,
                artist=args.artist,
            )

            print(f"Media added successfully. ID: {media_id}")

        except ValueError as error:
            print(f"Error: {error}")

    elif args.list:
        media_service = MediaService()

        try:
            print_media(media_service.list_media())
        except ValueError as error:
            print(f"Error: {error}")

    elif args.search is not None:
        media_service = MediaService()

        try:
            results = media_service.search_by_title(args.search)
            print_media(results)
        except ValueError as error:
            print(f"Error: {error}")

    # Review management
    elif args.review:
        media_id, rating, comment = args.review
        review_service = ReviewService()

        try:
            review_id = review_service.submit_review(
                user_id=args.user_id,
                media_id=media_id,
                rating=rating,
                comment=comment,
            )

            print(f"Review submitted successfully. Review ID: {review_id}")

        except ValueError as error:
            print(f"Error: {error}")

    elif args.show_reviews is not None:
        review_service = ReviewService()

        try:
            reviews = review_service.get_reviews(args.show_reviews)

            if not reviews:
                print("No reviews found.")
            else:
                for review in reviews:
                    print(
                        f"Review ID: {review['review_id']} | "
                        f"User: {review['username']} | "
                        f"Rating: {review['rating']:.1f}/5 | "
                        f"Comment: {review['comment']}"
                    )

        except ValueError as error:
            print(f"Error: {error}")

    elif args.top_rated:
        review_service = ReviewService()

        try:
            items = review_service.top_rated()

            if not items:
                print("No rated media found.")
            else:
                for item in items:
                    print(
                        f"ID: {item['media_id']} | "
                        f"Type: {item['media_type']} | "
                        f"Title: {item['title']} | "
                        f"Average rating: {item['average_rating']:.2f}/5 | "
                        f"Reviews: {item['review_count']}"
                    )

        except ValueError as error:
            print(f"Error: {error}")

    elif args.bulk_review:
        review_service = ReviewService()
        bulk_service = BulkReviewService(
            review_service=review_service
        )

        try:
            bulk_service.import_csv(
                file_name=args.bulk_review,
                user_id=args.user_id,
            )
        except (FileNotFoundError, PermissionError, OSError, ValueError) as error:
            print(f"Error: {error}")

    elif args.recommend is not None:
        review_service = ReviewService()

        try:
            recommendations = review_service.recommend(
                args.recommend,
                limit=10,
            )

            if not recommendations:
                print(
                    "No recommendations available. "
                    "Try again after more media has been reviewed."
                )
            else:
                print(f"Recommendations for user {args.recommend}:")

                for item in recommendations:
                    print(
                        f"ID: {item['media_id']} | "
                        f"Type: {item['media_type']} | "
                        f"Title: {item['title']} | "
                        f"Average Rating: {item['average_rating']} | "
                        f"Reviews: {item['review_count']}"
                    )

        except ValueError as error:
            print(f"Error: {error}")

    # Favorites and notifications
    elif (
        args.favorite is not None
        or args.unfavorite is not None
        or args.notification is not None
    ):
        notification_service = NotificationService()

        try:
            if args.favorite is not None:
                notification_service.subscribe(
                    args.user_id,
                    args.favorite,
                )
                print(
                    f"Successfully subscribed to media ID {args.favorite}."
                )

            elif args.unfavorite is not None:
                notification_service.unsubscribe(
                    args.user_id,
                    args.unfavorite,
                )
                print(
                    f"Successfully unsubscribed from media ID {args.unfavorite}."
                )

            elif args.notification is not None:
                notifications = notification_service.get_notifications(
                    args.user_id,
                    args.notification,
                )

                if not notifications:
                    print(
                        "No new notifications for this media. "
                        "You may not be subscribed, or there are no new reviews."
                    )
                else:
                    print(
                        f"Unread notifications for media ID "
                        f"{args.notification}:"
                    )

                    for notification in notifications:
                        print(
                            f"New review on your favorite media "
                            f"(ID {args.notification}) by user "
                            f"{notification['reviewer_id']}: "
                            f"'{notification['comment']}' "
                            f"(Rating: {notification['rating']}/5)"
                        )

        except ValueError as error:
            print(f"Error: {error}")


if __name__ == "__main__":
    main()
