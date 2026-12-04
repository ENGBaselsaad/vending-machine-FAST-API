def exact_change(amount, available):
    # Bounded subset sum, using binary groups to avoid iterating over every coin.
    if amount < 0:
        return None
    if amount == 0:
        return {}
    if amount > sum(d * q for d, q in available.items()):
        return None
    paths = {0: None}
    for denomination, quantity in sorted(available.items(), reverse=True):
        quantity = min(quantity, amount // denomination)
        group = 1
        while quantity:
            count = min(group, quantity)
            quantity -= count
            value = count * denomination
            for previous in list(paths):
                target = previous + value
                if target <= amount and target not in paths:
                    paths[target] = (previous, denomination, count)
            if amount in paths:
                result = {}
                while amount:
                    previous, d, count = paths[amount]
                    result[d] = result.get(d, 0) + count
                    amount = previous
                return result
            group *= 2
    return None
