import tkinter as tk
from tkinter import ttk, messagebox
import services


class TransactionsFrame(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller
        self.member_map = {}

        # Header
        header_frame = tk.Frame(self, bg="#1f3a5f", padx=15, pady=10)
        header_frame.pack(fill="x")
        tk.Label(
            header_frame,
            text="Savings & Financial Transactions",
            font=("Helvetica", 15, "bold"),
            bg="#1f3a5f",
            fg="white"
        ).pack(side="left")
        tk.Button(
            header_frame,
            text="Back to Dashboard",
            command=lambda: self.controller.show_frame("DashboardFrame")
        ).pack(side="right")

        content = tk.Frame(self, padx=15, pady=10)
        content.pack(fill="both", expand=True)

        # Left Panel: Transaction Entry
        form_frame = tk.LabelFrame(content, text="Record Deposit / Withdrawal", padx=12, pady=10, width=300)
        form_frame.pack(side="left", fill="y", padx=(0, 15))
        form_frame.pack_propagate(False)

        tk.Label(form_frame, text="Select Member:").pack(anchor="w")
        self.member_var = tk.StringVar()
        self.member_dropdown = ttk.Combobox(form_frame, textvariable=self.member_var, state="readonly")
        self.member_dropdown.pack(fill="x", pady=(0, 8))
        self.member_dropdown.bind("<<ComboboxSelected>>", self.update_balance_display)

        self.balance_label = tk.Label(
            form_frame,
            text="Savings Balance: KES 0.00",
            font=("Helvetica", 10, "bold"),
            fg="#1b5e20"
        )
        self.balance_label.pack(anchor="w", pady=(0, 10))

        tk.Label(form_frame, text="Transaction Type:").pack(anchor="w")
        self.type_var = tk.StringVar(value="Savings")
        ttk.Combobox(
            form_frame,
            textvariable=self.type_var,
            values=["Savings", "Withdrawal", "Share Capital"],
            state="readonly"
        ).pack(fill="x", pady=(0, 8))

        tk.Label(form_frame, text="Amount (KES):").pack(anchor="w")
        self.amount_entry = tk.Entry(form_frame)
        self.amount_entry.pack(fill="x", pady=(0, 8))

        tk.Label(form_frame, text="Reference (Optional):").pack(anchor="w")
        self.ref_entry = tk.Entry(form_frame)
        self.ref_entry.pack(fill="x", pady=(0, 12))

        tk.Button(
            form_frame,
            text="Submit Transaction",
            bg="#2e7d32",
            fg="white",
            command=self.process_transaction
        ).pack(fill="x", pady=5)

        # Right Panel: Filterable Transaction Ledger
        ledger_frame = tk.Frame(content)
        ledger_frame.pack(side="right", fill="both", expand=True)

        filter_bar = tk.Frame(ledger_frame)
        filter_bar.pack(fill="x", pady=(0, 8))

        tk.Label(filter_bar, text="Filter Member:").pack(side="left")
        self.filter_member_var = tk.StringVar(value="All Members")
        self.filter_member_cb = ttk.Combobox(
            filter_bar, textvariable=self.filter_member_var, state="readonly", width=24
        )
        self.filter_member_cb.pack(side="left", padx=6)
        self.filter_member_cb.bind("<<ComboboxSelected>>", lambda _e: self.refresh_ledger())

        tk.Label(filter_bar, text="Type:").pack(side="left", padx=(8, 0))
        self.filter_type_var = tk.StringVar(value="All")
        filter_type_cb = ttk.Combobox(
            filter_bar,
            textvariable=self.filter_type_var,
            values=["All", "Savings", "Withdrawal", "Share Capital", "Loan Repayment"],
            state="readonly",
            width=16
        )
        filter_type_cb.pack(side="left", padx=6)
        filter_type_cb.bind("<<ComboboxSelected>>", lambda _e: self.refresh_ledger())

        tree_container = tk.Frame(ledger_frame)
        tree_container.pack(fill="both", expand=True)

        scroll_y = ttk.Scrollbar(tree_container, orient="vertical")
        scroll_y.pack(side="right", fill="y")

        columns = ("date", "ref", "member", "type", "amount")
        self.tree = ttk.Treeview(
            tree_container, columns=columns, show="headings", yscrollcommand=scroll_y.set
        )
        self.tree.pack(side="left", fill="both", expand=True)
        scroll_y.config(command=self.tree.yview)

        for col, text, width, anchor in [
            ("date", "Date & Time", 130, "center"),
            ("ref", "Reference", 145, "center"),
            ("member", "Member", 180, "w"),
            ("type", "Type", 120, "center"),
            ("amount", "Amount (KES)", 120, "e"),
        ]:
            self.tree.heading(col, text=text)
            self.tree.column(col, width=width, anchor=anchor)

    def on_show(self):
        members = services.get_members(self.controller.session)
        self.member_map = {f"{m.member_no} - {m.full_name}": m.id for m in members}
        labels = list(self.member_map.keys())

        self.member_dropdown["values"] = labels
        self.filter_member_cb["values"] = ["All Members"] + labels
        self.filter_member_var.set("All Members")
        self.filter_type_var.set("All")

        self.update_balance_display()
        self.refresh_ledger()

    def update_balance_display(self, _event=None):
        selection = self.member_var.get()
        member_id = self.member_map.get(selection)
        if member_id is None:
            self.balance_label.config(text="Savings Balance: KES 0.00")
            return
        from models import Member
        member = self.controller.session.get(Member, member_id)
        if member:
            self.balance_label.config(
                text=f"Savings Balance: KES {member.total_savings:,.2f}"
            )

    def refresh_ledger(self):
        for item in self.tree.get_children():
            self.tree.delete(item)

        selected_filter = self.filter_member_var.get()
        member_id = self.member_map.get(selected_filter) if selected_filter != "All Members" else None
        tx_type = self.filter_type_var.get()

        txs = services.get_transactions(self.controller.session, member_id=member_id, tx_type=tx_type)
        for t in txs:
            member_label = f"{t.member.member_no} - {t.member.full_name}" if t.member else "Unknown"
            self.tree.insert(
                "", tk.END,
                values=(
                    t.date.strftime("%Y-%m-%d %H:%M"),
                    t.reference or "-",
                    member_label,
                    t.transaction_type,
                    f"{float(t.amount):,.2f}"
                )
            )

    def process_transaction(self):
        selection = self.member_var.get()
        member_id = self.member_map.get(selection)
        if member_id is None:
            messagebox.showwarning("Input Error", "Please select a member.")
            return

        try:
            tx, new_balance = services.record_transaction(
                self.controller.session,
                self.controller.current_user.id,
                member_id,
                self.type_var.get(),
                self.amount_entry.get(),
                self.ref_entry.get()
            )
            messagebox.showinfo(
                "Transaction Recorded",
                f"{tx.transaction_type} of KES {float(tx.amount):,.2f} recorded.\n"
                f"Updated Savings Balance: KES {new_balance:,.2f}"
            )
            self.amount_entry.delete(0, tk.END)
            self.ref_entry.delete(0, tk.END)
            self.update_balance_display()
            self.refresh_ledger()
        except ValueError as exc:
            messagebox.showerror("Transaction Denied", str(exc))