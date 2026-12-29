"""The Rectangle class from the second part of the assignment.

Requirements:
1. An instance needs length:int and width:int.
2. We can iterate over an instance.
3. Iterating gives the length first, then the width, as dicts:
   {'length': <value>} then {'width': <value>}.
"""


class Rectangle:
    def __init__(self, length: int, width: int):
        # The assignment asks for integers, so anything else is rejected here
        # instead of failing later with a confusing error.
        if not isinstance(length, int) or not isinstance(width, int):
            raise TypeError("length and width must be integers")
        self.length = length
        self.width = width

    def __iter__(self):
        # A generator: first yield the length, then the width.
        yield {"length": self.length}
        yield {"width": self.width}

    def __repr__(self):
        return f"Rectangle(length={self.length}, width={self.width})"
