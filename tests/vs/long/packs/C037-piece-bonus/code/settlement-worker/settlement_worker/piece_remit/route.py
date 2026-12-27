"""Who a shift of a picker is paid through."""
PAYROLL = "payroll"


def payee_of(conn, picker, day):
    """The agency of the picker, or PAYROLL for our own staff."""
    row = conn.execute("SELECT agency FROM pickers WHERE id = ?", (picker,)).fetchone()
    return (row and row["agency"]) or PAYROLL
