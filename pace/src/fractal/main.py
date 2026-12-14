import time

from mpi4py import MPI
from task import FractalTask
from fractal import *
from config import *

comm = MPI.COMM_WORLD
rank = comm.Get_rank()
size = comm.Get_size()

if rank == 0:
    # installieren im venv: python3 -m pip install pillow numpy
    import tkinter as tk

    from PIL import Image, ImageTk

    top_left = -4 + 2j
    bottom_right = 4 - 2j

    zoom = (1 / ZOOM_FACTOR) / 2

    tk_root = tk.Tk()
    label = tk.Label(tk_root)

    PALETTE = []


    def create_palette():
        global PALETTE

        PALETTE = []
        PALETTE += interpolate(COLOR1, COLOR2, int(NUM_COLORS / 2))
        PALETTE += interpolate(COLOR2, COLOR3, int(NUM_COLORS / 2))


    def interpolate(color1, color2, num_colors):
        colorpalette = []

        red_difference = color2[0] - color1[0]
        green_difference = color2[1] - color1[1]
        blue_difference = color2[2] - color1[2]

        red_delta = red_difference / (num_colors - 1)
        green_delta = green_difference / (num_colors - 1)
        blue_delta = blue_difference / (num_colors - 1)

        for i in range(num_colors):
            colorpalette += [
                int(color1[0] + red_delta * i),
                int(color1[1] + green_delta * i),
                int(color1[2] + blue_delta * i)
            ]

        return colorpalette


    def draw():
        """
        Zeichnet mit den aktuellen Werten von top_left
        und bottom_right das Julia Set.
        Soll nur vom Master Prozess ausgeführt werden.
        Wird bei jedem Zoom neu ausgeführt.
        """
        start = time.time()
        next_row = 0

        # stores 1 Byte for each pixel on the screen
        buffer = bytearray(NUM_COLS * NUM_ROWS)

        # we first send a task to all processes
        for target_rank in range(1, size):
            if next_row >= NUM_ROWS:
                break
            last_row = min(NUM_ROWS - 1, next_row + CHUNK_SIZE - 1)
            comm.send(
                FractalTask(
                    next_row, last_row, top_left, bottom_right
                ),
                dest=target_rank,
                tag=TAG_NEXT,
            )
            next_row += CHUNK_SIZE

        # now we send tasks only to the processes that have signaled they are ready
        status = MPI.Status()
        rows_written = 0
        while rows_written < NUM_ROWS:
            res_first_row, res_last_row, iteration_arr = comm.recv(
                source=MPI.ANY_SOURCE, tag=TAG_NEXT, status=status
            )

            # First send new task so the worker does not wait too long
            if next_row < NUM_ROWS:
                target_rank = status.Get_source()
                first_row = next_row
                last_row = min(
                    NUM_ROWS - 1, next_row + CHUNK_SIZE - 1
                )
                next_row += CHUNK_SIZE
                task = FractalTask(
                    first_row, last_row, top_left, bottom_right
                )
                comm.send(task, dest=target_rank, tag=TAG_NEXT)

            # Now process what got sent
            start_idx = res_first_row * NUM_COLS

            end_idx = (
                              res_last_row + 1
                      ) * NUM_COLS  # end_idx ist exclusive
            if len(iteration_arr) != end_idx - start_idx:
                print(
                    "Error: wrong result size from process",
                    status.Get_source(),
                )
                comm.Abort(1)
            buffer[start_idx:end_idx] = iteration_arr

            rows_written += res_last_row - res_first_row + 1

        # Now show on screen

        # P = Farbpalettenmodus
        image = Image.frombytes(
            "P", (NUM_COLS, NUM_ROWS), bytes(buffer)
        )
        image.putpalette(PALETTE)
        res = ImageTk.PhotoImage(image)
        label.configure(image=res)
        print(f"{time.time() - start}s for drawing")
        # if we do not do this assignment, canvas is going to get garbage collected
        label.image = res


    def zoom_in(event):
        """Zooms in by a factor of ZOOM_FACTOR by setting
        top_left / bottom_right and then redrawing"""
        global top_left
        global bottom_right

        clicked = complex_from_screen_coordinates(
            top_left, bottom_right, event.x, event.y
        )

        width_plane = (bottom_right.real - top_left.real) * zoom
        height_plane = (top_left.imag - bottom_right.imag) * zoom

        top_left = clicked + complex(-width_plane, height_plane)
        bottom_right = clicked + complex(width_plane, -height_plane)

        draw()


    def zoom_out(event):
        """Zooms out by a factor of ZOOM_FACTOR by setting"""
        global top_left
        global bottom_right

        clicked = complex_from_screen_coordinates(
            top_left, bottom_right, event.x, event.y
        )

        width_plane = (bottom_right.real - top_left.real) * (ZOOM_FACTOR / 2)
        height_plane = (top_left.imag - bottom_right.imag) * (ZOOM_FACTOR / 2)

        top_left = clicked + complex(-width_plane, height_plane)
        bottom_right = clicked + complex(width_plane, -height_plane)

        draw()


    create_palette()
    draw()
    label.bind("<Button-1>", zoom_in)
    label.bind("<Button-3>", zoom_out)
    label.pack()
    tk.mainloop()
    for process in range(1, size):
        comm.send(None, dest=process, tag=TAG_NEXT)
else:
    while True:
        # TODO messen was das Verhältnis von Rechen- zu Wartezeit ist (dominiert Latenz oder Rechendauer?)
        # TODO man kann Tasks prefetchen, sodass immer mehrere in der Pipeline sind.
        #  Um einen Vorteil dadurch zu bekommen muss man aber die nicht blockierenden Aufrufe benutzen
        curr_task = comm.recv(source=0, tag=TAG_NEXT)
        if curr_task is None:
            break

        result = curr_task.execute()
        # send our result and signal that we are ready for more work
        comm.send(result, dest=0, tag=TAG_NEXT)
