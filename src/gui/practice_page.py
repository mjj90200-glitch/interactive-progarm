"""PracticePage -- interactive Q&A practice with real-time observer feedback."""

import customtkinter as ctk

from src.gui.base_page import BasePage
from src.gui.gui_controller import GUIController
from src.observers.exercise_session import ExerciseSession
from src.observers.session_observers import (
    ScoreCard, TimerTracker, ProgressTracker, QuestionDisplay,
)


class PracticePage(BasePage):
    """Interactive practice page -- students answer questions one by one.

    Integrates Observer pattern: ExerciseSession notifies ScoreCard,
    TimerTracker, ProgressTracker, QuestionDisplay which update the CTk widgets.
    """

    def __init__(self, master, controller: GUIController, **kwargs) -> None:
        super().__init__(master, controller, **kwargs)
        self._session: ExerciseSession = None
        self._score = ScoreCard()
        self._timer = TimerTracker()
        self._progress = ProgressTracker()
        self._question = QuestionDisplay()
        self._timer_after_id = None
        self._book = None

    def build_ui(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(4, weight=1)

        # Title
        ctk.CTkLabel(
            self, text="交互式练习",
            font=ctk.CTkFont(size=22, weight="bold"),
        ).grid(row=0, column=0, sticky="w", padx=24, pady=(24, 4))

        # Setup bar (only shown before session starts)
        self._setup_frame = ctk.CTkFrame(self, fg_color="transparent")
        self._setup_frame.grid(row=1, column=0, sticky="ew", padx=24, pady=4)

        ctk.CTkLabel(
            self._setup_frame, text="选择习题集:", font=ctk.CTkFont(size=13),
        ).pack(side="left", padx=(0, 6))

        self._book_var = ctk.StringVar(value="请选择...")
        self._book_menu = ctk.CTkOptionMenu(
            self._setup_frame, values=["请先刷新..."], variable=self._book_var,
            width=200,
        )
        self._book_menu.pack(side="left", padx=(0, 8))

        self._refresh_books_btn = ctk.CTkButton(
            self._setup_frame, text="刷新", width=60,
            command=self._on_refresh_books,
        )
        self._refresh_books_btn.pack(side="left", padx=(0, 12))

        ctk.CTkLabel(
            self._setup_frame, text="学生姓名:", font=ctk.CTkFont(size=13),
        ).pack(side="left", padx=(0, 6))

        self._name_entry = ctk.CTkEntry(self._setup_frame, width=120, placeholder_text="小明")
        self._name_entry.pack(side="left", padx=(0, 12))

        self._start_btn = ctk.CTkButton(
            self._setup_frame, text="▶ 开始练习", height=32,
            command=self._on_start,
        )
        self._start_btn.pack(side="left")

        # Session info bar (shown during session)
        self._info_bar = ctk.CTkFrame(self, fg_color="transparent")
        self._info_bar.grid_columnconfigure(1, weight=1)

        self._progress_label = ctk.CTkLabel(
            self._info_bar, text="进度: 0/0",
            font=ctk.CTkFont(size=14),
        )
        self._progress_label.grid(row=0, column=0, sticky="w", padx=(0, 24))

        self._progress_bar = ctk.CTkProgressBar(self._info_bar, width=200)
        self._progress_bar.grid(row=0, column=1, sticky="ew", padx=(0, 12))
        self._progress_bar.set(0)

        self._timer_label = ctk.CTkLabel(
            self._info_bar, text="⏱ 00:00",
            font=ctk.CTkFont(size=16, weight="bold"),
        )
        self._timer_label.grid(row=0, column=2, sticky="e", padx=(0, 12))

        self._score_label = ctk.CTkLabel(
            self._info_bar, text="✓ 0  ✗ 0",
            font=ctk.CTkFont(size=14),
        )
        self._score_label.grid(row=0, column=3, sticky="e")

        # Question card
        self._question_card = ctk.CTkFrame(self)
        self._question_card.grid(row=3, column=0, sticky="ew", padx=24, pady=8)
        self._question_card.grid_columnconfigure(0, weight=1)

        self._question_index_label = ctk.CTkLabel(
            self._question_card, text="",
            font=ctk.CTkFont(size=12),
            text_color=("gray50", "gray60"),
        )

        self._question_label = ctk.CTkLabel(
            self._question_card, text="",
            font=ctk.CTkFont(size=40, weight="bold"),
        )

        self._answer_entry = ctk.CTkEntry(
            self._question_card, width=180, height=45,
            font=ctk.CTkFont(size=24),
            placeholder_text="输入答案...",
            justify="center",
        )
        self._answer_entry.bind("<Return>", lambda e: self._on_submit())

        self._submit_btn = ctk.CTkButton(
            self._question_card, text="确认提交", height=38, width=120,
            font=ctk.CTkFont(size=15, weight="bold"),
            command=self._on_submit,
        )

        # Feedback
        self._feedback_label = ctk.CTkLabel(
            self, text="",
            font=ctk.CTkFont(size=15, weight="bold"),
        )

        # Result area (shown after completion)
        self._result_frame = ctk.CTkFrame(self)

    def on_enter(self) -> None:
        self._on_refresh_books()
        self._show_setup()

    def on_leave(self) -> None:
        self._stop_timer()
        if self._session:
            self._session.detach_all()
            self._session = None

    # -- Setup phase --

    def _show_setup(self) -> None:
        self._setup_frame.grid()
        self._info_bar.grid_forget()
        self._question_card.grid_forget()
        self._feedback_label.grid_forget()
        self._result_frame.grid_forget()
        self._start_btn.configure(state="normal")

    def _on_refresh_books(self) -> None:
        files = self.controller.list_exercise_books()
        if not files:
            files = ["(无习题集)"]
        self._book_menu.configure(values=files)
        if files and files[0] != "(无习题集)":
            self._book_var.set(files[0])

    def _on_start(self) -> None:
        filename = self._book_var.get()
        if not filename or filename in ("请选择...", "(无习题集)"):
            self.show_error("无法开始", "请先选择习题集")
            return

        student_name = self._name_entry.get().strip() or "小明"

        try:
            self._book = self.controller.load_exercise_book(filename)
        except Exception as e:
            self.show_error("加载失败", str(e))
            return

        # Create session and attach observers
        self._session = self.controller.create_exercise_session(self._book, student_name)
        self._session.attach(self._score)
        self._session.attach(self._timer)
        self._session.attach(self._progress)
        self._session.attach(self._question)

        # Switch to session UI
        self._setup_frame.grid_forget()
        self._show_session_ui()

        # Start
        self._session.start()
        self._refresh_all_widgets()
        self._start_timer()
        self._answer_entry.focus()

    # -- Session UI --

    def _show_session_ui(self) -> None:
        self._info_bar.grid(row=1, column=0, sticky="ew", padx=24, pady=(8, 4))

        self._question_card.grid(row=3, column=0, sticky="ew", padx=24, pady=8)
        self._question_index_label.pack(pady=(16, 4))
        self._question_label.pack(pady=(4, 16))
        self._answer_entry.pack(pady=(0, 8))
        self._answer_entry.delete(0, "end")
        self._submit_btn.pack(pady=(4, 16))

        self._feedback_label.grid(row=4, column=0, padx=24, pady=4)

    # -- Timer --

    def _start_timer(self) -> None:
        self._tick()

    def _tick(self) -> None:
        if self._session and not self._session.is_completed:
            self._session.tick_timer()
            self._refresh_timer()
            self._timer_after_id = self.after(1000, self._tick)

    def _stop_timer(self) -> None:
        if self._timer_after_id is not None:
            self.after_cancel(self._timer_after_id)
            self._timer_after_id = None

    # -- Answer submission --

    def _on_submit(self) -> None:
        if not self._session or self._session.is_completed:
            return

        answer_str = self._answer_entry.get().strip()
        if not answer_str:
            self._feedback_label.configure(
                text="请输入答案", text_color=("orange", "orange"),
            )
            self._feedback_label.grid(row=4, column=0, padx=24, pady=4)
            return

        try:
            answer = int(answer_str)
        except ValueError:
            self._feedback_label.configure(
                text="请输入有效的整数", text_color=("red", "lightcoral"),
            )
            self._feedback_label.grid(row=4, column=0, padx=24, pady=4)
            return

        self._session.submit_answer(answer)
        self._refresh_all_widgets()

        if self._session.is_completed:
            self._on_session_complete()
        else:
            self._answer_entry.delete(0, "end")
            self._answer_entry.focus()

    # -- Widget refresh (called after observer notification) --

    def _refresh_all_widgets(self) -> None:
        self._refresh_question()
        self._refresh_progress()
        self._refresh_score()
        self._refresh_feedback()

    def _refresh_question(self) -> None:
        if self._session.is_completed:
            return
        self._question_index_label.configure(
            text=f"第 {self._progress.current_index} 题 / 共 {self._progress.total} 题",
        )
        formula = self._session.get_current_formula()
        self._question_label.configure(text=str(formula))

    def _refresh_progress(self) -> None:
        self._progress_label.configure(
            text=f"进度: {self._progress.label}",
        )
        self._progress_bar.set(self._progress.fraction)

    def _refresh_timer(self) -> None:
        self._timer_label.configure(text=f"⏱ {self._timer.formatted}")

    def _refresh_score(self) -> None:
        self._score_label.configure(
            text=f"✓ {self._score.correct}  ✗ {self._score.wrong}",
        )

    def _refresh_feedback(self) -> None:
        fb = self._score.last_feedback
        if not fb:
            return
        if fb.get("is_correct"):
            self._feedback_label.configure(
                text="✅ 正确！", text_color=("green", "lightgreen"),
            )
        else:
            self._feedback_label.configure(
                text=f"❌ 错误！正确答案是 {fb.get('correct_answer', '?')}",
                text_color=("red", "lightcoral"),
            )
        self._feedback_label.grid(row=4, column=0, padx=24, pady=4)

    # -- Completion --

    def _on_session_complete(self) -> None:
        self._stop_timer()

        # Hide question card
        self._question_card.grid_forget()
        self._feedback_label.grid_forget()

        # Show result
        result = self._session.get_graded_result()
        self._result_frame.grid(row=3, column=0, sticky="ew", padx=24, pady=8)
        self._result_frame.grid_columnconfigure(0, weight=1)

        for child in self._result_frame.winfo_children():
            child.destroy()

        ctk.CTkLabel(
            self._result_frame,
            text="🎉 练习完成！",
            font=ctk.CTkFont(size=28, weight="bold"),
        ).pack(pady=(20, 8))

        ctk.CTkLabel(
            self._result_frame,
            text=f"得分: {result.correct}/{result.total} ({result.score_percent:.0f}%)",
            font=ctk.CTkFont(size=20),
        ).pack(pady=4)

        ctk.CTkLabel(
            self._result_frame,
            text=f"用时: {self._timer.formatted}",
            font=ctk.CTkFont(size=16),
        ).pack(pady=4)

        if result.wrong_entries:
            ctk.CTkLabel(
                self._result_frame,
                text=f"错题: {result.wrong} 道",
                font=ctk.CTkFont(size=14),
                text_color=("red", "lightcoral"),
            ).pack(pady=4)

        # Save record
        try:
            record = self._session.get_record()
            for entry in record:
                entry.correct_answer = entry.formula.get_answer()
            filepath = self.controller.save_record(record)
            ctk.CTkLabel(
                self._result_frame,
                text=f"已保存至: {filepath}",
                font=ctk.CTkFont(size=11),
                text_color=("gray50", "gray60"),
            ).pack(pady=(8, 4))
        except Exception as e:
            ctk.CTkLabel(
                self._result_frame,
                text=f"保存失败: {e}",
                font=ctk.CTkFont(size=11),
                text_color=("red", "lightcoral"),
            ).pack(pady=(8, 4))

        # New session button
        ctk.CTkButton(
            self._result_frame, text="再来一次", height=36, width=120,
            font=ctk.CTkFont(size=14),
            command=self._on_restart,
        ).pack(pady=(12, 20))

    def _on_restart(self) -> None:
        self._stop_timer()
        if self._session:
            self._session.detach_all()
            self._session = None
        self._result_frame.grid_forget()
        self._show_setup()
