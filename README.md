# Campus Café Simulation

This project was developed for my Operating Systems course. It simulates a café where multiple customers place orders and baristas prepare drinks while sharing equipment and inventory.

The purpose of this project was to explore multithreading, synchronization, and resource management in Python.

## Key Features

- Producer-consumer model with a bounded FIFO order queue
- Mutex locks and condition variables to manage shared resources
- Semaphores to control equipment availability
- Consistent resource acquisition to prevent deadlock
- Thread-safe inventory management and order tracking
- Assertions to verify order completion and inventory accuracy

## Running the Simulation

Requires Python 3. No additional libraries are needed.

```bash
python cafe_sim.py
```

The simulation runs with 10 customers, 3 baristas, 2 espresso machines, and 1 blender by default.
