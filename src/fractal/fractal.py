from config import *


def imaginary_part_from_screen_coords(
	top_left_local, bottom_right_local, y
):
	return (bottom_right_local.imag - top_left_local.imag) * y / (
		NUM_ROWS - 1
	) + top_left_local.imag


def real_part_from_screen_coords(
	top_left_local, bottom_right_local, x
):
	return (bottom_right_local.real - top_left_local.real) * x / (
		NUM_COLS - 1
	) + top_left_local.real


def complex_from_screen_coordinates(
	top_left_local, bottom_right_local, x, y
):
	"""Calculate the complex number that is represented
	by the screen coordinates (x,y)"""
	real_part = real_part_from_screen_coords(
		top_left_local, bottom_right_local, x
	)
	imaginary_part = imaginary_part_from_screen_coords(
		top_left_local, bottom_right_local, y
	)
	return complex(real_part, imaginary_part)
