import sys

from mpi4py import MPI

comm = MPI.COMM_WORLD
rank = comm.Get_rank()
size = comm.Get_size()
if size == 1:
	sys.exit()
print("rank:" + str(rank))

if rank == 0:
	data = {"a": 7, "b": 3.14}
	comm.send(data, dest=1, tag=11)
elif rank == 1:
	data = comm.recv(source=0, tag=11)
	print(data)
