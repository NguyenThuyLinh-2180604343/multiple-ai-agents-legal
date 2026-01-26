def calculate_total(price, quantity)
    total = price * quantity

    if total > 100
        print("Apply discount")
        total = total - 10

    return total

print(calculate_total(20, 6))
