from __future__ import annotations

from typing import Any

import plotly.graph_objects as go


def _figure_html(figure: go.Figure) -> str:
    return figure.to_html(
        full_html=False,
        include_plotlyjs=False,
        config={'displayModeBar': False, 'responsive': True},
    )


def net_worth_chart(result: dict[str, Any]) -> str:
    series = result.get('series', [])
    if not series:
        return ''

    months = [point['month'] for point in series]
    years = [month / 12 for month in months]
    buy = [point['buy_net_worth'] for point in series]
    rent = [point['rent_net_worth'] for point in series]

    figure = go.Figure()
    figure.add_trace(go.Scatter(
        x=years,
        y=buy,
        mode='lines',
        name='Покупка в ипотеку',
        line={'color': '#0d6efd', 'width': 3},
        hovertemplate='%{y:,.0f} ₽<extra>Покупка</extra>',
    ))
    figure.add_trace(go.Scatter(
        x=years,
        y=rent,
        mode='lines',
        name='Аренда + инвестиции',
        line={'color': '#198754', 'width': 3},
        hovertemplate='%{y:,.0f} ₽<extra>Аренда</extra>',
    ))

    break_even = result.get('break_even_month')
    if break_even:
        figure.add_vline(
            x=break_even / 12,
            line_width=2,
            line_dash='dash',
            line_color='#dc3545',
            annotation_text=f'Точка безубыточности: {break_even} мес.',
            annotation_position='top',
        )

    figure.update_layout(
        title='Чистое состояние: покупка против аренды',
        xaxis_title='Горизонт, лет',
        yaxis_title='Чистое состояние, ₽',
        hovermode='x unified',
        legend={'orientation': 'h', 'yanchor': 'bottom', 'y': 1.02, 'x': 0},
        margin={'l': 20, 'r': 20, 't': 70, 'b': 40},
        template='plotly_white',
    )
    return _figure_html(figure)


def cost_structure_chart(result: dict[str, Any]) -> str:
    costs = result.get('cost_structure', {})
    labels = ['Основной долг', 'Проценты', 'Налог', 'Содержание', 'Коммунальные']
    keys = ['principal', 'interest', 'tax', 'maintenance', 'utilities']
    values = [costs.get(key, 0) for key in keys]

    figure = go.Figure(go.Bar(
        x=values,
        y=labels,
        orientation='h',
        marker_color=['#0d6efd', '#6c757d', '#ffc107', '#fd7e14', '#20c997'],
        text=[f'{value:,.0f} ₽' for value in values],
        textposition='outside',
        hovertemplate='%{x:,.0f} ₽<extra>%{y}</extra>',
    ))
    figure.update_layout(
        title='Из чего состоит платёж в первом месяце',
        xaxis_title='Сумма, ₽',
        margin={'l': 20, 'r': 40, 't': 60, 'b': 40},
        template='plotly_white',
        height=360,
    )
    return _figure_html(figure)


def sensitivity_chart(result: dict[str, Any]) -> str:
    rows = result.get('sensitivity', [])
    if not rows:
        return ''

    horizons = sorted({row['horizon_years'] for row in rows})
    rates = sorted({row['annual_rate'] for row in rows})
    values = {
        (row['horizon_years'], row['annual_rate']): row['difference']
        for row in rows
    }
    z = [
        [values.get((horizon, rate), 0) for rate in rates]
        for horizon in horizons
    ]

    figure = go.Figure(go.Heatmap(
        z=z,
        x=[f'{rate:.1f}%' for rate in rates],
        y=[f'{horizon} лет' for horizon in horizons],
        colorscale='RdYlGn',
        zmid=0,
        text=[[f'{value:,.0f}' for value in row] for row in z],
        texttemplate='%{text}',
        hovertemplate='Горизонт %{y}, ставка %{x}<br>Разница: %{z:,.0f} ₽<extra></extra>',
        colorbar={'title': 'Разница, ₽'},
    ))
    figure.update_layout(
        title='Чувствительность: разница «покупка минус аренда»',
        xaxis_title='Ставка по ипотеке',
        yaxis_title='Горизонт',
        margin={'l': 20, 'r': 20, 't': 60, 'b': 40},
        template='plotly_white',
        height=420,
    )
    return _figure_html(figure)


def build_charts(result: dict[str, Any]) -> dict[str, str]:
    return {
        'net_worth': net_worth_chart(result),
        'cost_structure': cost_structure_chart(result),
        'sensitivity': sensitivity_chart(result),
    }
