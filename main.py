import tkinter as tk
from tkinter import messagebox
import bcrypt
from database import get_session
from models import User
import services
from views.members_frame import MembersFrame
from views.transactions_frame import TransactionsFrame
from views.loans_frame import LoansFrame
from views.reports_frame import ReportsFrame


class YetuSaccoApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Yetu SACCO Financial Management System")
        self.geometry("1120x680")
        self.minsize(960, 600)

        self.current_user = None
        self.session = get_session()

        # Container that properly expands all stacked frames
        self.container = tk.Frame(self)
        self.container.pack(fill="both", expand=True)
        self.container.grid_rowconfigure(0, weight=1)
        self.container.grid_columnconfigure(0, weight=1)

        self.frames = {}
        for FrameClass in (
            LoginFrame,
            DashboardFrame,
            MembersFrame,
            TransactionsFrame,
            LoansFrame,
            ReportsFrame,
        ):
            frame = FrameClass(parent=self.container, controller=self)
            self.frames[FrameClass.__name__] = frame
            frame.grid(row=0, column=0, sticky="nsew")

        self.show_frame("LoginFrame")

    def show_frame(self, page_name):
        frame = self.frames[page_name]
        frame.tkraise()
        if hasattr(frame, "on_show"):
            frame.on_show()


class LoginFrame(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent, bg="#f0f4f8")
        self.controller = controller

        card = tk.Frame(self, bg="white", padx=40, pady=35, relief="groove", bd=1)
        card.place(relx=0.5, rely=0.5, anchor="center")

        tk.Label(
            card, text="Yetu SACCO Management System",
            font=("Helvetica", 18, "bold"), bg="white", fg="#1f3a5f"
        ).pack(pady=(0, 6))
        tk.Label(
            card, text="Staff Portal Login",
            font=("Helvetica", 11), bg="white", fg="#546e7a"
        ).pack(pady=(0, 20))

        tk.Label(card, text="Username", bg="white").pack(anchor="w")
        self.username_entry = tk.Entry(card, width=30, font=("Helvetica", 11))
        self.username_entry.pack(pady=(2, 12))

        tk.Label(card, text="Password", bg="white").pack(anchor="w")
        self.password_entry = tk.Entry(card, show="*", width=30, font=("Helvetica", 11))
        self.password_entry.pack(pady=(2, 20))
        self.password_entry.bind("<Return>", lambda _e: self.attempt_login())

        tk.Button(
            card, text="Login", command=self.attempt_login,
            bg="#1565c0", fg="white", font=("Helvetica", 11, "bold"),
            width=24, pady=6
        ).pack()

    def on_show(self):
        self.password_entry.delete(0, tk.END)
        self.username_entry.focus_set()

    def attempt_login(self):
        username = self.username_entry.get().strip()
        raw_password = self.password_entry.get()

        if not username or not raw_password:
            messagebox.showwarning("Input Required", "Please enter both username and password.")
            return

        user = self.controller.session.query(User).filter_by(username=username).first()
        if user and bcrypt.checkpw(raw_password.encode("utf-8"), user.password_hash.encode("utf-8")):
            self.controller.current_user = user
            self.password_entry.delete(0, tk.END)
            self.controller.show_frame("DashboardFrame")
        else:
            messagebox.showerror("Login Failed", "Invalid username or password.")


class DashboardFrame(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent, bg="#f4f6f9")
        self.controller = controller

        # Top Bar
        top_bar = tk.Frame(self, bg="#1f3a5f", padx=20, pady=14)
        top_bar.pack(fill="x")

        self.header_label = tk.Label(
            top_bar, text="Yetu SACCO Dashboard",
            font=("Helvetica", 16, "bold"), bg="#1f3a5f", fg="white"
        )
        self.header_label.pack(side="left")

        tk.Button(
            top_bar, text="Logout", bg="#c62828", fg="white",
            command=self.logout, padx=12
        ).pack(side="right")

        # KPI Cards Section
        kpi_container = tk.Frame(self, bg="#f4f6f9", padx=20, pady=20)
        kpi_container.pack(fill="x")

        self.kpi_labels = {}
        kpi_specs = [
            ("total_members", "Active Members", "#1565c0"),
            ("total_savings", "Total SACCO Savings", "#2e7d32"),
            ("total_loans_issued", "Total Loans Issued", "#6a1b9a"),
            ("total_outstanding_loans", "Outstanding Loans", "#e65100"),
            ("pending_loans_count", "Pending Applications", "#37474f"),
        ]
        for idx, (key, title, color) in enumerate(kpi_specs):
            kpi_container.grid_columnconfigure(idx, weight=1)
            card = tk.Frame(kpi_container, bg="white", padx=14, pady=16, relief="groove", bd=1)
            card.grid(row=0, column=idx, padx=6, sticky="nsew")
            tk.Label(card, text=title, font=("Helvetica", 10), bg="white", fg="#546e7a").pack(anchor="w")
            val_label = tk.Label(card, text="0", font=("Helvetica", 15, "bold"), bg="white", fg=color)
            val_label.pack(anchor="w", pady=(6, 0))
            self.kpi_labels[key] = val_label

        # Main Navigation Menu (created once — fixes duplicate button bug)
        menu_frame = tk.LabelFrame(
            self, text="SACCO Operations Menu", font=("Helvetica", 12, "bold"),
            bg="white", padx=25, pady=25
        )
        menu_frame.pack(fill="both", expand=True, padx=26, pady=(0, 26))

        for col in range(2):
            menu_frame.grid_columnconfigure(col, weight=1)
        for row in range(2):
            menu_frame.grid_rowconfigure(row, weight=1)

        nav_buttons = [
            ("1. Member Registration & Management", "Register, search, update, and manage SACCO members", "MembersFrame", "#1565c0", 0, 0),
            ("2. Savings & Financial Transactions", "Record deposits, withdrawals, share capital & view balances", "TransactionsFrame", "#2e7d32", 0, 1),
            ("3. Loan Management & Repayments", "Apply for loans, approve/reject, record repayments & balances", "LoansFrame", "#e65100", 1, 0),
            ("4. Reports & Member Statements", "Generate SACCO summaries, member statements & CSV/TXT exports", "ReportsFrame", "#4527a0", 1, 1),
        ]

        for title, subtitle, target, color, r, c in nav_buttons:
            btn = tk.Button(
                menu_frame,
                text=f"{title}\n\n{subtitle}",
                bg=color,
                fg="white",
                font=("Helvetica", 12, "bold"),
                wraplength=380,
                justify="center",
                padx=20,
                pady=20,
                command=lambda t=target: self.controller.show_frame(t)
            )
            btn.grid(row=r, column=c, padx=14, pady=14, sticky="nsew")

    def on_show(self):
        user = self.controller.current_user
        role_name = user.role.name if user and user.role else "Staff"
        self.header_label.config(text=f"Yetu SACCO Dashboard  |  Welcome, {user.username} ({role_name})")

        stats = services.get_dashboard_summary(self.controller.session)
        self.kpi_labels["total_members"].config(text=str(stats["total_members"]))
        self.kpi_labels["total_savings"].config(text=f"KES {stats['total_savings']:,.2f}")
        self.kpi_labels["total_loans_issued"].config(text=f"KES {stats['total_loans_issued']:,.2f}")
        self.kpi_labels["total_outstanding_loans"].config(text=f"KES {stats['total_outstanding_loans']:,.2f}")
        self.kpi_labels["pending_loans_count"].config(text=str(stats["pending_loans_count"]))

    def logout(self):
        self.controller.current_user = None
        self.controller.show_frame("LoginFrame")


if __name__ == "__main__":
    app = YetuSaccoApp()
    app.mainloop()