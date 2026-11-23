import time

blocks = []
CHUNK_SIZE = 64 * 1024 * 1024
PAGE_SIZE = 4096

print("CloudOps Sentinel memory simulation started")

try:
    for i in range(12):
        block = bytearray(CHUNK_SIZE)

        # Touch each memory page to commit physical memory
        for offset in range(0, CHUNK_SIZE, PAGE_SIZE):
            block[offset] = 1

        blocks.append(block)
        print(f"Allocated and touched: {(i + 1) * 64} MiB")
        time.sleep(2)

    print("768 MiB allocated. Holding for 90 seconds.")
    time.sleep(180)

finally:
    blocks.clear()
    print("Memory released. Simulation completed.")
