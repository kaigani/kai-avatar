"""Check recorded labels and final frame hashes without calling a reviewer."""
from release import AVATAR, digest, record, verify

BUILD = "14 Camera response"
REQUIRED = ("-36", "36", "-90", "90")


def passed(rows):
    """Each of the four required views must independently meet the cutoff."""
    eligible = [r for r in rows if r["angle"] in REQUIRED]
    return (len(eligible) == len(REQUIRED)
            and {r["angle"] for r in eligible} == set(REQUIRED)
            and len({r["review"] for r in eligible}) == len(REQUIRED)
            and len({r["build"] for r in eligible}) == 1
            and all(r["verdict"] == "PHOTO" and 80 <= r["confidence"] <= 100 for r in eligible))


def check_reviews():
    from check_views import views

    verify()
    log = record("assessments.json")
    rows = log["results"]
    if len({r["review"] for r in rows}) != len(rows):
        raise ValueError("Assessment identifier reused")
    for row in rows:
        qualified = row["verdict"] == "PHOTO" and 80 <= row["confidence"] <= 100
        if qualified != row["pass"]:
            raise ValueError(f"Inconsistent classification in {row['review']}")
    current = [row for row in rows if row["build"] == BUILD]
    if not passed(current):
        raise ValueError("Incomplete, conflicting or below-threshold assessments")
    for angle in (*REQUIRED, "start"):
        matches = [r for r in current if r["angle"] == angle]
        if len(matches) != 1 or matches[0]["sha256"] != digest(AVATAR / views[angle]):
            raise ValueError(f"Missing or changed frame for {angle}")
    print(f"Checked {len(rows)} recorded classifications and five final frames.")


if __name__ == "__main__":
    check_reviews()
