from inventory.models import Rack, Bin


LEVEL_MAP = {
    "A": 1,
    "B": 2,
    "C": 3,
    "D": 4,
    "E": 5,
    "F": 6,
    "G": 7,
    "H": 8,
    "I": 9,
}


def parse_sap_bin(bin_code: str):
    """
    Parse SAP bin code format:

    Example:
    101A0101

    Structure:
    101 = Rack
    A   = Level
    01  = Row
    01  = Column
    """

    code = str(bin_code).strip()

    if len(code) < 8:
        raise ValueError(f"Invalid SAP bin code: {bin_code}")

    rack_code = code[:3]

    level_letter = code[3].upper()
    level = LEVEL_MAP.get(level_letter)

    if not level:
        raise ValueError(f"Invalid level letter: {level_letter}")

    try:
        row = int(code[4:6])
        column = int(code[6:8])
    except ValueError:
        raise ValueError(f"Invalid row/column in bin code: {bin_code}")

    return rack_code, level, row, column


def get_or_create_bin(bin_code: str):
    """
    Resolve bin from SAP bin code.
    Automatically creates rack and bin if not exist.
    """

    rack_code, level, row, column = parse_sap_bin(bin_code)

    # -----------------------
    # CREATE RACK
    # -----------------------

    rack, _ = Rack.objects.get_or_create(
        code=rack_code
    )

    # -----------------------
    # CREATE BIN
    # -----------------------

    bin_obj, created = Bin.objects.get_or_create(
        rack=rack,
        level=level,
        row=row,
        column=column,
        defaults={
            "full_bin_code": bin_code
        }
    )

    # if bin existed but full_bin_code empty
    if not bin_obj.full_bin_code:
        bin_obj.full_bin_code = bin_code
        bin_obj.save()

    return bin_obj