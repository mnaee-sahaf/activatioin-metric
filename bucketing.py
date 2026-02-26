"""Map activation count to bucket label and define display order."""

BUCKET_ORDER = ["0", "1", "2-3", "4-7", "8-14", "15+"]


def activation_count_to_bucket(count: int) -> str:
    """Map activation count to bucket label."""
    if count <= 0:
        return "0"
    if count == 1:
        return "1"
    if count <= 3:
        return "2-3"
    if count <= 7:
        return "4-7"
    if count <= 14:
        return "8-14"
    return "15+"
