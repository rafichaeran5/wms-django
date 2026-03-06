from inventory.models import Rack, Bin
from inventory.services.rack_config import RACK_LAYOUT


LEVEL_LETTERS = {
    1: "A",
    2: "B",
    3: "C",
    4: "D",
    5: "E",
    6: "F",
    7: "G",
    8: "H",
    9: "I",
}


def generate_bins():
    """
    Generate all rack bins based on rack_config layout.

    Example bin code:
    101A0101
    """

    levels = [1, 2, 3, 4, 9]

    created_count = 0

    for rack_code, (rows, cols) in RACK_LAYOUT.items():

        rack, _ = Rack.objects.get_or_create(
            code=str(rack_code)
        )

        for level in levels:

            level_letter = LEVEL_LETTERS[level]

            for row in range(1, rows + 1):

                for col in range(1, cols + 1):

                    full_bin_code = f"{rack_code}{level_letter}{row:02d}{col:02d}"

                    _, created = Bin.objects.get_or_create(
                        rack=rack,
                        level=level,
                        row=row,
                        column=col,
                        defaults={
                            "full_bin_code": full_bin_code
                        }
                    )

                    if created:
                        created_count += 1

    print(f"Total bins created: {created_count}")