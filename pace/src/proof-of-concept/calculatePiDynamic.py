import math
import sys

from mpi4py import MPI

TAG_NEXT = 1

DEPTH = int(sys.argv[1]) if len(sys.argv) > 1 else 250000000

comm = MPI.COMM_WORLD
rank = comm.Get_rank()
size = comm.Get_size()

NUMBER_OF_CHUNKS = max(size - 1, 1) * 200


def calculate_chunk_sum(chunk_number):
    start = chunk_number * DEPTH // NUMBER_OF_CHUNKS + 1
    end = (chunk_number + 1) * DEPTH // NUMBER_OF_CHUNKS
    sum = 0
    for i in range(start, end + 1):
        sum += 1 / pow(i, 2)
    return sum


worker_sum = 0

if size == 1:
    for chunk in range(NUMBER_OF_CHUNKS):
        worker_sum += calculate_chunk_sum(chunk)

elif rank == 0:
    status = MPI.Status()
    next_chunk = size - 1
    active_processes = size - 1
    while next_chunk < NUMBER_OF_CHUNKS:
        comm.recv(source=MPI.ANY_SOURCE, tag=TAG_NEXT, status=status)
        comm.send(next_chunk, dest=status.Get_source(), tag=TAG_NEXT)
        next_chunk += 1
    while active_processes > 0:
        comm.recv(source=MPI.ANY_SOURCE, tag=TAG_NEXT, status=status)
        comm.send(-1, dest=status.Get_source(), tag=TAG_NEXT)
        active_processes -= 1

else:

    curr_chunk = rank - 1
    while curr_chunk != -1:
        worker_sum += calculate_chunk_sum(curr_chunk)
        comm.send(0, dest=0, tag=TAG_NEXT)
        curr_chunk = comm.recv(source=0, tag=TAG_NEXT)

whole_sum = comm.reduce(worker_sum, op=MPI.SUM, root=0)
if rank == 0:
    print(math.sqrt(whole_sum * 6))
