from inventory.models import Bin

RACK_LAYOUT = {

    # ===== FLOOR 1 =====
    101: (7, 6),
    102: (7, 6),
    103: (7, 6),
    104: (7, 6),

    105: (7, 3),
    106: (7, 3),
    107: (7, 3),
    108: (7, 3),
    109: (7, 3),
    110: (7, 3),

    111: (8, 2),

    # ===== FLOOR 2 =====
    201: (8, 2),

    202: (6, 4),
    203: (6, 4),
    204: (6, 4),
    205: (6, 4),
    206: (6, 4),
    207: (6, 4),
    208: (6, 4),
    209: (6, 4),

    210: (9, 2),

    # ===== FLOOR 3 =====
    301: (1, 4),
    302: (1, 4),

    # ===== OTHER =====
    401: (3, 5),
    402: (3, 5),
    403: (3, 5),
    404: (3, 5),
    405: (3, 5),
    406: (3, 5),
}

# rack dynamic range
DYNAMIC_RACKS = range(501, 504)


def is_dynamic_rack(rack_code: int) -> bool:
    return rack_code in DYNAMIC_RACKS


def get_rack_layout(rack_code: int):

    # normal rack
    if rack_code in RACK_LAYOUT:
        return RACK_LAYOUT[rack_code]

    # dynamic rack
    if is_dynamic_rack(rack_code):

        bins = Bin.objects.filter(rack__code=str(rack_code))

        if not bins.exists():
            return (3, 1)

        max_column = max(b.column for b in bins)

        return (3, max_column)

    # default fallback
    return (5, 5)