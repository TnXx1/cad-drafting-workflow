"""Check shaft length and external gear reference center distance in mm."""
from argparse import ArgumentParser
from decimal import Decimal, InvalidOperation

def positive(value):
    number = Decimal(value)
    if not number.is_finite() or number <= 0:
        raise ValueError
    return number

if __name__ == "__main__":
    parser = ArgumentParser()
    for key in ("segments", "length", "d1", "d2", "center"):
        parser.add_argument(key)
    args = parser.parse_args()
    try:
        total = sum(map(positive, args.segments.split(",")))
        center = (positive(args.d1) + positive(args.d2)) / 2
        dl = total - positive(args.length)
        dc = center - positive(args.center)
    except (ValueError, InvalidOperation):
        parser.error("Use positive finite mm values and comma-separated segments")
    print(f"length_mm={total} delta_mm={dl} center_mm={center} delta_mm={dc}")

