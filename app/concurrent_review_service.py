from concurrent.futures import ThreadPoolExecutor, as_completed

from app.review_service import ReviewService


class ConcurrentReviewService:

    def __init__(self, db_path):
        # One service instance; each operation opens its own
        # SQLite connection through get_connection().
        self.review_service = ReviewService(db_path=db_path)


    def submit_reviews(self, submissions, max_workers=5):
        """
        Each submission is a dictionary containing:
        user_id, media_id, rating, and comment.
        """
        if max_workers < 1:
            raise ValueError("max_workers must be positive.")

        results = []

        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = {
                executor.submit(
                    self.review_service.submit_review,
                    submission["user_id"],
                    submission["media_id"],
                    submission["rating"],
                    submission["comment"],
                ): submission
                for submission in submissions
            }

            for future in as_completed(futures):
                submission = futures[future]

                try:
                    review_id = future.result()

                    results.append({
                        "success": True,
                        "review_id": review_id,
                        "media_id": submission["media_id"],
                    })

                except (ValueError, RuntimeError, OSError) as error:
                    results.append({
                        "success": False,
                        "media_id": submission.get("media_id"),
                        "error": str(error),
                    })

        return results
