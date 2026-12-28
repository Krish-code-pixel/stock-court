
import pandas as pd


# --------------------------------------------------
# 1. Find a financial statement row safely
# --------------------------------------------------

def get_series(statement, possible_names):
    """
    Find a financial item even when Yahoo Finance
    uses slightly different names.

    Returns yearly values, oldest year first.
    """

    if statement is None or statement.empty:
        return None

    for name in possible_names:
        if name in statement.index:
            values = statement.loc[name].dropna().sort_index()

            if not values.empty:
                return values.astype(float)

    return None


# --------------------------------------------------
# 2. Annual and Cumulative Cash Conversion
# --------------------------------------------------

def cash_conversion(income_statement, cash_flow):
    """
    Measures how much operating cash a company generates
    compared with its reported net income.

    Formula:
    Operating Cash Flow / Net Income
    """

    profit = get_series(
        income_statement,
        ["Net Income", "Net Income Common Stockholders"]
    )

    cash = get_series(
        cash_flow,
        ["Operating Cash Flow",
         "Cash Flow From Continuing Operating Activities"]
    )

    if profit is None or cash is None:
        return None

    paired = pd.concat(
        [
            profit.rename("profit"),
            cash.rename("cash")
        ],
        axis=1
    ).dropna()

    if paired.empty:
        return None

    # Annual cash conversion
    paired["cash_conversion"] = (
        paired["cash"] / paired["profit"].where(paired["profit"] != 0)
    )

    # Cumulative cash conversion across available years
    total_profit = paired["profit"].sum()
    total_cash = paired["cash"].sum()

    cumulative = None

    if total_profit > 0:
        cumulative = total_cash / total_profit

    return {
        "annual_data": paired,
        "cumulative_ratio": cumulative,
        "years": len(paired),
        "total_profit": total_profit,
        "total_cash": total_cash
    }
# --------------------------------------------------
# 3. Annual Accruals Ratio
# --------------------------------------------------


def accruals_ratio(income_statement, balance_sheet, cash_flow):
    """
    Calculates annual accruals ratio.

    Formula:
    (Net Income - Operating Cash Flow) / Average Total Assets

    Average Total Assets uses the current and previous
    financial year's closing assets.
    """

    profit = get_series(
        income_statement,
        ["Net Income", "Net Income Common Stockholders"]
    )

    cash = get_series(
        cash_flow,
        [
            "Operating Cash Flow",
            "Cash Flow From Continuing Operating Activities"
        ]
    )

    assets = get_series(
        balance_sheet,
        ["Total Assets"]
    )

    if profit is None or cash is None or assets is None:
        return None

    # Calculate average assets BEFORE joining the statements.
    # This preserves the previous year's assets as opening data.
    average_assets = (
        assets + assets.shift(1)
    ) / 2

    paired = pd.concat(
        [
            profit.rename("profit"),
            cash.rename("cash"),
            average_assets.rename("average_assets")
        ],
        axis=1
    ).dropna()

    if paired.empty:
        return None

    # Avoid division by zero or invalid asset values.
    paired = paired[paired["average_assets"] > 0].copy()

    if paired.empty:
        return None

    paired["accruals"] = paired["profit"] - paired["cash"]

    paired["accruals_ratio"] = (
        paired["accruals"] / paired["average_assets"]
    )

    return {
        "annual_data": paired[
            ["profit", "cash", "average_assets",
             "accruals", "accruals_ratio"]
        ],
        "average_ratio": paired["accruals_ratio"].mean(),
        "years": len(paired)
    }

# --------------------------------------------------
# 4. Annual Receivables vs Revenue Growth
# --------------------------------------------------

def receivables_vs_revenue(income_statement, balance_sheet):
    """
    Compares annual revenue growth with annual
    receivables growth.

    Faster receivables growth may deserve investigation.
    """

    revenue = get_series(
        income_statement,
        ["Total Revenue", "Operating Revenue"]
    )

    receivables = get_series(
        balance_sheet,
        ["Accounts Receivable", "Receivables",
         "Net Receivables"]
    )

    if revenue is None or receivables is None:
        return None

    paired = pd.concat(
        [
            revenue.rename("revenue"),
            receivables.rename("receivables")
        ],
        axis=1
    ).dropna()

    if len(paired) < 2:
        return None

    paired["revenue_growth"] = (
        paired["revenue"].pct_change() * 100
    )

    paired["receivables_growth"] = (
        paired["receivables"].pct_change() * 100
    )

    paired["growth_difference"] = (
        paired["receivables_growth"]
        - paired["revenue_growth"]
    )

    paired = paired.dropna()

    if paired.empty:
        return None

    return {
        "annual_data": paired,
        "latest_revenue_growth": paired["revenue_growth"].iloc[-1],
        "latest_receivables_growth": paired["receivables_growth"].iloc[-1],
        "latest_difference": paired["growth_difference"].iloc[-1],
        "years": len(paired)
    }


# --------------------------------------------------
# 5. Complete Earnings Quality Report
# --------------------------------------------------

def earnings_quality_report(income_statement, balance_sheet, cash_flow):
    """
    Combines all earnings quality metrics into one report.

    Each metric retains its own historical data coverage.
    """

    cash_result = cash_conversion(
        income_statement,
        cash_flow
    )

    accruals_result = accruals_ratio(
        income_statement,
        balance_sheet,
        cash_flow
    )

    receivables_result = receivables_vs_revenue(
        income_statement,
        balance_sheet
    )

    return {
        "cash_conversion": cash_result,
        "accruals_ratio": accruals_result,
        "receivables_vs_revenue": receivables_result,

        "data_coverage": {
            "cash_conversion_years": (
                cash_result["years"] if cash_result else 0
            ),

            "accruals_ratio_years": (
                accruals_result["years"] if accruals_result else 0
            ),

            "receivables_vs_revenue_years": (
                receivables_result["years"] if receivables_result else 0
            )
        }
    }
