from inventory.models import Rack, Bin


def generate_staging_rack_bins(rack_code: int, columns: int = 20):

    if rack_code not in [501, 502, 503]:
        raise ValueError("Staging rack must be 501–503")

    rack, _ = Rack.objects.get_or_create(code=str(rack_code))

    level = "A"

    created = 0

    for row in range(1, 4):

        for col in range(1, columns + 1):

            bin_code = f"{rack_code}{level}{row:02}{col:02}"

            # lookup pakai full_bin_code
            bin_obj, was_created = Bin.objects.get_or_create(
                full_bin_code=bin_code,
                defaults={
                    "rack": rack,
                    "level": level,
                    "row": row,
                    "column": col
                }
            )

            if was_created:
                created += 1

    return created