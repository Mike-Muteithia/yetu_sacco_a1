import tkinter as tk
from tkinter import ttk, messagebox
import services


class LoansFrame(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller
        self.member_map = {}
        self.row_to_loan = {}
        self.selected_loan_id = None

        # Header
        header_frame = tk.Frame(self, bg="#1f3a5f", padx=15, pady=10)
        header_frame.pack(fill="x")
        tk.Label(
            header_frame,
            text="Loan Applications, Approvals & Repayments",
            font=("Helvetica", 15, "bold"),
            bg="#1f3a5f",
            fg="white"
        ).pack(side="left")
        tk.Button(
            header_frame,
            text="Back to Dashboard",
            command=lambda: self.controller.show_frame("DashboardFrame")
        ).pack(side="right")

        body = tk.Frame(self, padx=15, pady=10)
        body.pack(fill="both", expand=True)

        # Left Column: Apply Form + Repayment Form
        left_panel = tk.Frame(body, width=300)
        left_panel.pack(side="left", fill="y", padx=(0, 15))
        left_panel.pack_propagate(False)

        # 1. Loan Application Box
        apply_box = tk.LabelFrame(left_panel, text="Apply for New Loan", padx=10, pady=8)
        apply_box.pack(fill="x", pady=(0, 12))

        tk.Label(apply_box, text="Member:").pack(anchor="w")
        self.member_var = tk.StringVar()
        self.member_dropdown = ttk.Combobox(apply_box, textvariable=self.member_var, state="readonly")
        self.member_dropdown.pack(fill="x", pady=(0, 6))

        tk.Label(apply_box, text="Loan Principal (KES):").pack(anchor="w")
        self.principal_entry = tk.Entry(apply_box)
        self.principal_entry.pack(fill="x", pady=(0, 6))

        tk.Label(apply_box, text="Annual Interest Rate (%):").pack(anchor="w")
        self.rate_entry = tk.Entry(apply_box)
        self.rate_entry.insert(0, "12.0")
        self.rate_entry.pack(fill="x", pady=(0, 6))

        tk.Label(apply_box, text="Duration (Months):").pack(anchor="w")
        self.duration_entry = tk.Entry(apply_box)
        self.duration_entry.insert(0, "12")
        self.duration_entry.pack(fill="x", pady=(0, 8))

        tk.Button(
            apply_box, text="Submit Loan Application", bg="#1565c0", fg="white",
            command=self.handle_apply
        ).pack(fill="x")

        # 2. Loan Repayment Box
        repay_box = tk.LabelFrame(left_panel, text="Record Loan Repayment", padx=10, pady=8)
        repay_box.pack(fill="x")

        self.selected_loan_label = tk.Label(
            repay_box, text="Selected Loan: None", font=("Helvetica", 9, "bold"), fg="#37474f"
        )
        self.selected_loan_label.pack(anchor="w", pady=(0, 6))

        tk.Label(repay_box, text="Repayment Amount (KES):").pack(anchor="w")
        self.repay_amount_entry = tk.Entry(repay_box)
        self.repay_amount_entry.pack(fill="x", pady=(0, 6))

        tk.Label(repay_box, text="Reference (Optional):").pack(anchor="w")
        self.repay_ref_entry = tk.Entry(repay_box)
        self.repay_ref_entry.pack(fill="x", pady=(0, 8))

        tk.Button(
            repay_box, text="Record Repayment", bg="#2e7d32", fg="white",
            command=self.handle_repayment
        ).pack(fill="x")

        # Right Column: Filter, Approve/Reject Controls, Loans Table
        right_panel = tk.Frame(body)
        right_panel.pack(side="right", fill="both", expand=True)

        action_bar = tk.Frame(right_panel)
        action_bar.pack(fill="x", pady=(0, 8))

        tk.Label(action_bar, text="Filter Status:").pack(side="left")
        self.status_filter = tk.StringVar(value="All")
        status_cb = ttk.Combobox(
            action_bar,
            textvariable=self.status_filter,
            values=["All", "Pending", "Approved", "Rejected", "Paid"],
            state="readonly",
            width=12
        )
        status_cb.pack(side="left", padx=6)
        status_cb.bind("<<ComboboxSelected>>", lambda _e: self.refresh_table())

        tk.Button(
            action_bar, text="Reject Selected", bg="#c62828", fg="white",
            command=lambda: self.handle_decision("Rejected")
        ).pack(side="right", padx=4)
        tk.Button(
            action_bar, text="Approve Selected", bg="#2e7d32", fg="white",
            command=lambda: self.handle_decision("Approved")
        ).pack(side="right", padx=4)

        tree_frame = tk.Frame(right_panel)
        tree_frame.pack(fill="both", expand=True)

        scroll_y = ttk.Scrollbar(tree_frame, orient="vertical")
        scroll_y.pack(side="right", fill="y")

        columns = ("id", "date", "member", "principal", "months", "payable", "repaid", "balance", "status")
        self.tree = ttk.Treeview(
            tree_frame, columns=columns, show="headings", yscrollcommand=scroll_y.set
        )
        self.tree.pack(side="left", fill="both", expand=True)
        scroll_y.config(command=self.tree.yview)

        for col, text, width, anchor in [
            ("id", "ID", 40, "center"),
            ("date", "Applied", 85, "center"),
            ("member", "Member", 145, "w"),
            ("principal", "Principal", 90, "e"),
            ("months", "Mos", 45, "center"),
            ("payable", "Total Payable", 95, "e"),
            ("repaid", "Repaid", 90, "e"),
            ("balance", "Remaining Bal", 100, "e"),
            ("status", "Status", 80, "center"),
        ]:
            self.tree.heading(col, text=text)
            self.tree.column(col, width=width, anchor=anchor)

        self.tree.bind("<<TreeviewSelect>>", self.on_loan_select)

    def on_show(self):
        members = services.get_members(self.controller.session)
        self.member_map = {f"{m.member_no} - {m.full_name}": m.id for m in members}
        self.member_dropdown["values"] = list(self.member_map.keys())
        self.selected_loan_id = None
        self.selected_loan_label.config(text="Selected Loan: None")
        self.refresh_table()

    def refresh_table(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        self.row_to_loan.clear()

        loans = services.get_loans(self.controller.session, status=self.status_filter.get())
        for loan in loans:
            member_name = f"{loan.member.member_no} - {loan.member.full_name}" if loan.member else "Unknown"
            row_id = self.tree.insert(
                "", tk.END,
                values=(
                    loan.id,
                    loan.application_date.strftime("%Y-%m-%d"),
                    member_name,
                    f"{float(loan.principal):,.2f}",
                    loan.duration_months,
                    f"{loan.total_payable:,.2f}",
                    f"{loan.total_repaid:,.2f}",
                    f"{loan.remaining_balance:,.2f}",
                    loan.status
                )
            )
            self.row_to_loan[row_id] = loan

    def on_loan_select(self, _event):
        selection = self.tree.selection()
        if not selection:
            return
        loan = self.row_to_loan.get(selection[0])
        if not loan:
            return
        self.selected_loan_id = loan.id
        self.selected_loan_label.config(
            text=f"Loan #{loan.id} ({loan.status}) | Bal: KES {loan.remaining_balance:,.2f}"
        )

    def handle_apply(self):
        member_id = self.member_map.get(self.member_var.get())
        if member_id is None:
            messagebox.showwarning("Input Error", "Please select a member.")
            return
        try:
            loan = services.apply_for_loan(
                self.controller.session,
                self.controller.current_user.id,
                member_id,
                self.principal_entry.get(),
                self.rate_entry.get(),
                self.duration_entry.get()
            )
            messagebox.showinfo(
                "Application Submitted",
                f"Loan #{loan.id} submitted (Status: Pending).\n"
                f"Estimated Monthly Installment: KES {loan.monthly_installment:,.2f}\n"
                f"Total Payable: KES {loan.total_payable:,.2f}"
            )
            self.principal_entry.delete(0, tk.END)
            self.refresh_table()
        except ValueError as exc:
            messagebox.showerror("Application Error", str(exc))

    def handle_decision(self, decision):
        if not self.controller.current_user.has_permission("LOAN_APPROVE"):
            messagebox.showerror("Access Denied", "Only System Administrators can approve or reject loans.")
            return
        if self.selected_loan_id is None:
            messagebox.showwarning("Select Loan", "Please select a Pending loan from the table.")
            return
        try:
            loan = services.decide_loan(
                self.controller.session,
                self.controller.current_user.id,
                self.selected_loan_id,
                decision
            )
            messagebox.showinfo("Loan Updated", f"Loan #{loan.id} has been {loan.status}.")
            self.selected_loan_id = None
            self.selected_loan_label.config(text="Selected Loan: None")
            self.refresh_table()
        except ValueError as exc:
            messagebox.showerror("Action Denied", str(exc))

    def handle_repayment(self):
        if self.selected_loan_id is None:
            messagebox.showwarning("Select Loan", "Please select an Approved loan from the table.")
            return
        try:
            loan = services.record_loan_repayment(
                self.controller.session,
                self.controller.current_user.id,
                self.selected_loan_id,
                self.repay_amount_entry.get(),
                self.repay_ref_entry.get()
            )
            messagebox.showinfo(
                "Repayment Recorded",
                f"Repayment applied to Loan #{loan.id}.\n"
                f"Updated Remaining Balance: KES {loan.remaining_balance:,.2f}\n"
                f"Loan Status: {loan.status}"
            )
            self.repay_amount_entry.delete(0, tk.END)
            self.repay_ref_entry.delete(0, tk.END)
            self.selected_loan_label.config(
                text=f"Loan #{loan.id} ({loan.status}) | Bal: KES {loan.remaining_balance:,.2f}"
            )
            self.refresh_table()
        except ValueError as exc:
            messagebox.showerror("Repayment Error", str(exc))