import math
import time


# Berechnung von Pi ohne MPI
def calculate_pi(num):
    sum = 0
    for i in range(1, num):
        sum += 1 / pow(i, 2)
    return math.sqrt(sum * 6)


start = time.time()
print(calculate_pi(10000000))
end = time.time()
print(f"{end - start} seconds.")
