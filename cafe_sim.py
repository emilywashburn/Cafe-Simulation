# ==========================================
# 1. IMPORTS
# ==========================================

import threading
import time
import random

# ==========================================
# 2. CAFE CONFIGURATION
# ==========================================

NUM_CUSTOMERS = 10
NUM_BARISTAS = 3
MAX_ORDER_QUEUE = 5
ESPRESSO_MACHINES = 2
BLENDERS = 1


# ==========================================
# 3. DRINK RECIPES
# ==========================================

# Create a dictionary containing the recipes
recipes = {
    "coffee": {"coffee": 1},
    "latte": {"coffee": 1, "milk": 1},
    "frappuccino": {"milk": 1, "syrup": 1},
    "special": {"coffee": 1, "milk": 1},
}

# Identify which equipment each drink needs
equipment_requirements = {
    "coffee": ["espresso"],
    "latte": ["espresso"],
    "frappuccino": ["blender"],
    "special": ["espresso", "blender"],
}

# ==========================================
# 4. ORDER
# ==========================================


def create_order(order_id, customer_id, drink_type):
    order = {
        "order_id": order_id,
        "customer_id": customer_id,
        "drink_type": drink_type,
        "status": "waiting",
    }

    return order


# ==========================================
# 5. INVENTORY
# ==========================================

# Initialize inventory
inventory = {"coffee": 20, "milk": 20, "syrup": 12}

# Protect inventory checking and deduction from race conditions
inventory_lock = threading.Lock()


def has_ingredients(drink_type):
    recipe = recipes[drink_type]
    for ingredient, amount in recipe.items():
        if inventory[ingredient] < amount:
            return False
    return True


def use_ingredients(drink_type):
    with inventory_lock:
        if not has_ingredients(drink_type):
            return False
        recipe = recipes[drink_type]
        for ingredient, amount in recipe.items():
            inventory[ingredient] -= amount
        return True


# ==========================================
# 6. BOUNDED ORDER QUEUE
# AI assisted section
# ==========================================


order_queue = []
queue_lock = threading.Lock()

# Both condition variables share the same lock to protect the queue
not_full = threading.Condition(queue_lock)
not_empty = threading.Condition(queue_lock)

# indicates whether customers are finished submitting orders
customers_finished = False


def add_order(order):
    with not_full:

        # wait while the queue is at maximum capacity
        while len(order_queue) >= MAX_ORDER_QUEUE:
            not_full.wait()

        # add the new order to the quueue
        order_queue.append(order)

        # notify a waiting barista that an order is available
        not_empty.notify()


def remove_order():
    with not_empty:

        # wait while the queue is empty and customers are still active
        while len(order_queue) == 0 and not customers_finished:
            not_empty.wait()

        # if no orders remain and customers are finished, exit
        if len(order_queue) == 0 and customers_finished:
            return None

        # remove the oldest order
        order = order_queue.pop(0)

        # notify a waiting customer that space is available
        not_full.notify()

        return order


# ==========================================
# 7. EQUIPMENT MANAGEMENT
# ==========================================

espresso_semaphore = threading.Semaphore(ESPRESSO_MACHINES)
blender_semaphore = threading.Semaphore(BLENDERS)


def prepare_drink(drink_type):
    equipment = equipment_requirements[drink_type]

    espresso_acquired = False
    blender_acquired = False

    # Acquire equipment in a consistent order to prevent circular wait
    try:
        if "espresso" in equipment:
            espresso_semaphore.acquire()
            espresso_acquired = True

        if "blender" in equipment:
            blender_semaphore.acquire()
            blender_acquired = True

        time.sleep(1)
    # Release acquired equipment even if an exception occurs
    finally:
        if blender_acquired:
            blender_semaphore.release()
        if espresso_acquired:
            espresso_semaphore.release()


# ==========================================
# 8. EVENT LOGGING AND RESULTS
# ==========================================

log_lock = threading.Lock()
results_lock = threading.Lock()

completed_orders = []
rejected_orders = []


def log_event(message):
    with log_lock:
        print(message)


def record_result(order):
    with results_lock:
        if order["status"] == "completed":
            completed_orders.append(order)
        elif order["status"] == "rejected":
            rejected_orders.append(order)


# ==========================================
# 9. CUSTOMER BEHAVIOR (PRODUCER)
# ==========================================


def customer(customer_id):
    drink_type = random.choice(list(recipes.keys()))

    order = create_order(customer_id, customer_id, drink_type)
    add_order(order)
    log_event(f"Customer {customer_id} ordered {drink_type}")


# ==========================================
# 10. BARISTA BEHAVIOR (CONSUMER)
# AI assisted section
# ==========================================


def barista(barista_id):
    while True:

        # get the next order from the queue
        order = remove_order()

        # no orders remain and customers are finished
        if order is None:
            log_event(f"Barista {barista_id} is finished working.")
            break

        drink_type = order["drink_type"]

        # check inventory and deduct ingredients
        if not use_ingredients(drink_type):
            order["status"] = "rejected"
            record_result(order)

            log_event(
                f"Barista {barista_id} rejected order "
                f"{order['order_id']} - insufficient ingredients"
            )
            continue

        # prepare the drink using the required equipment
        order["status"] = "preparing"

        log_event(
            f"Barista {barista_id} preparing order "
            f"{order['order_id']} ({drink_type})"
        )

        prepare_drink(drink_type)

        # mark the order completed
        order["status"] = "completed"
        record_result(order)

        log_event(f"Barista {barista_id} completed order " f"{order['order_id']}")


# ==========================================
# 11. MAIN SIMULATION
# ==========================================


def main():
    barista_threads = []
    customer_threads = []

    # create and start 3 barista threads
    for barista_id in range(1, NUM_BARISTAS + 1):
        thread = threading.Thread(target=barista, args=(barista_id,))
        barista_threads.append(thread)
        thread.start()

    # create and start 10 customer threads
    for customer_id in range(1, NUM_CUSTOMERS + 1):
        thread = threading.Thread(target=customer, args=(customer_id,))
        customer_threads.append(thread)
        thread.start()

    for thread in customer_threads:
        thread.join()

    global customers_finished

    # Wake waiting baristas so they can finish processing and terminate
    with not_empty:
        customers_finished = True
        not_empty.notify_all()

    for thread in barista_threads:
        thread.join()

    print("\n=== Campus Cafe Results ===")
    print(f"Total customers: {NUM_CUSTOMERS}")
    print(f"Completed orders: {len(completed_orders)}")
    print(f"Rejected orders: {len(rejected_orders)}")
    print(f"Remaining inventory: {inventory}")

    # Verify all orders were accounted for
    total_processed = len(completed_orders) + len(rejected_orders)

    assert total_processed == NUM_CUSTOMERS, "ERROR: Some orders were not processed!"

    # Verify inventory never became negative
    for ingredient, amount in inventory.items():
        assert amount >= 0, f"ERROR: {ingredient} inventory is negative!"

    # Verify no order was recorded twice
    processed_ids = [order["order_id"] for order in completed_orders + rejected_orders]

    assert len(processed_ids) == len(
        set(processed_ids)
    ), "ERROR: Duplicate orders detected!"

    print("All basic verification checks passed!")


if __name__ == "__main__":
    main()
