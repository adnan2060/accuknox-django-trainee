"""Tests for the Rectangle class."""

from django.test import SimpleTestCase

from .rectangle import Rectangle


class RectangleTests(SimpleTestCase):
    def test_length_and_width_are_stored(self):
        rectangle = Rectangle(10, 5)
        self.assertEqual(rectangle.length, 10)
        self.assertEqual(rectangle.width, 5)

    def test_iteration_yields_length_then_width(self):
        self.assertEqual(
            list(Rectangle(10, 5)),
            [{"length": 10}, {"width": 5}],
        )

    def test_order_holds_for_other_values(self):
        self.assertEqual(
            list(Rectangle(3, 7)),
            [{"length": 3}, {"width": 7}],
        )

    def test_can_be_unpacked(self):
        length_entry, width_entry = Rectangle(4, 2)
        self.assertEqual(length_entry, {"length": 4})
        self.assertEqual(width_entry, {"width": 2})

    def test_non_integer_values_are_rejected(self):
        with self.assertRaises(TypeError):
            Rectangle("10", 5)
        with self.assertRaises(TypeError):
            Rectangle(10, 5.5)
