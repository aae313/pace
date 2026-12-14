import numpy as np
from config import *


class FractalTask:
	def __init__(
		self, first_row, last_row, top_left_local, bottom_right_local
	):
		self.first_row = first_row
		self.last_row = last_row
		self.top_left = top_left_local
		self.bottom_right = bottom_right_local

	def get_complex_number_array(self):
		# np.arange ist quasi wie range()
		column_numbers = np.arange(
			NUM_COLS
		)  # array mit [0,1,2, ...999]
		row_numbers = np.arange(self.first_row, self.last_row + 1)
		real_parts = (
			self.bottom_right.real - self.top_left.real
		) * column_numbers / (  # real parts für jede spalte
			NUM_COLS - 1
		) + self.top_left.real
		imaginary_parts = (
			self.bottom_right.imag - self.top_left.imag
		) * row_numbers / (  # imaginär parts für jede zeile
			NUM_ROWS - 1
		) + self.top_left.imag

		grid = np.meshgrid(real_parts, imaginary_parts)
		# ravel "flatmappt" das grid in ein array, wie es in der ausgabe sowieso erwartet wird
		return (grid[0] + 1j * grid[1]).ravel()

	def execute(self):
		complex_numbers = self.get_complex_number_array()

		iterations = np.zeros(complex_numbers.size, dtype=np.uint8)
		indexes_arr = np.arange(complex_numbers.size)

		for iteration in range(MAX_ITER):
			not_escaped = (
				complex_numbers.real * complex_numbers.real
				+ complex_numbers.imag * complex_numbers.imag
				< SQ_MAX_ESCAPE
			)
			if not not_escaped.all():
				# Behalte nur die Stellen, bei denen der Wert nicht escaped ist
				indexes_arr = indexes_arr[not_escaped]
				complex_numbers = complex_numbers[not_escaped]
			iterations[indexes_arr] += 1

			# Iterationsschritt Julia Menge
			complex_numbers = (
				complex_numbers * complex_numbers + ITER_ADD_VAL
			)

		return self.first_row, self.last_row, iterations.tobytes()
