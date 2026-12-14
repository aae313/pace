import math
import sys

from mpi4py import MPI

DEPTH = int(sys.argv[1]) if len(sys.argv) > 1 else 250000000
comm = MPI.COMM_WORLD
rank = comm.Get_rank()
size = comm.Get_size()


def calculate_partial_sum(rank, size, depth):
	index = rank + 1
	sum = 0
	while index <= depth:
		sum += 1 / pow(index, 2)
		index += size

	return sum


def calculate_pi(rank, size, depth):
	sum = calculate_partial_sum(rank, size, depth)
	summe = comm.reduce(sum, op=MPI.SUM, root=0)

	if rank == 0:
		print(math.sqrt(summe * 6))


calculate_pi(rank, size, DEPTH)
