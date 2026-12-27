def compare_calculations(left, right):
    return {
        'left': left,
        'right': right,
        'payment': right.monthly_payment - left.monthly_payment,
        'break_even': (right.break_even_month or 0) - (left.break_even_month or 0),
        'buy_net_worth': right.buy_net_worth - left.buy_net_worth,
        'rent_net_worth': right.rent_net_worth - left.rent_net_worth,
        'npv': right.npv_difference - left.npv_difference,
        'difference': right.difference - left.difference,
    }
