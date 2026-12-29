import csv
from pathlib import Path

from app.review_service import ReviewService


class BulkReviewService:

    def __init__(self, review_service=None):
        self.review_service = review_service or ReviewService()


    def import_csv(self, file_name, user_id):
        file_path = Path(file_name)

        if not file_path.is_file():
            raise FileNotFoundError(
                f"CSV file not found: {file_path}"
            )

        imported = 0
        skipped = 0

        with file_path.open(
            "r",
            encoding="utf-8-sig",
            newline="",
        ) as csv_file:

            reader = csv.reader(csv_file)

            for line_number, row in enumerate(reader, start=1):

                # Skip blank lines.
                if not row or all(not value.strip() for value in row):
                    continue

                # Accept an optional header row.
                if line_number == 1 and [
                    value.strip().lower() for value in row
                ] == ["media_id", "rating", "comment"]:
                    continue

                if len(row) != 3:
                    print(
                        f"Warning: line {line_number} skipped. "
                        "Expected: media_id,rating,comment"
                    )
                    skipped += 1
                    continue

                media_id_text, rating_text, comment = row

                try:
                    media_id = int(media_id_text.strip())
                    rating = float(rating_text.strip())

                    self.review_service.submit_review(
                        user_id=user_id,
                        media_id=media_id,
                        rating=rating,
                        comment=comment,
                    )

                    imported += 1

                except (ValueError, TypeError) as error:
                    print(
                        f"Warning: line {line_number} skipped. "
                        f"{error}"
                    )
                    skipped += 1

        print("\nBulk import completed.")
        print(f"Imported: {imported}")
        print(f"Skipped: {skipped}")

        return {
            "imported": imported,
            "skipped": skipped,
        }
