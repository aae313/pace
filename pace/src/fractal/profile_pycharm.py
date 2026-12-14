from task import FractalTask

top_left = -1 + 0.5j
bottom_right = 1 - 0.5j

FractalTask(0, 5000, top_left, bottom_right).execute()
