"""
durak.py — Игра в Дурака (подкидной и переводной).
Запуск: py -3.12 C:\\jarvis\\durak.py
Или из Jarvis: "сыграем в дурака"
"""

import tkinter as tk
from tkinter import messagebox
import random
from dataclasses import dataclass, field
from typing import Optional

# ─── Карты ───────────────────────────────────────────────────────
SUITS  = ["♠", "♣", "♦", "♥"]
RANKS  = ["6","7","8","9","10","J","Q","K","A"]
RANKS_24 = ["9","10","J","Q","K","A"]
RANKS_52 = ["2","3","4","5","6","7","8","9","10","J","Q","K","A"]

SUIT_COLORS = {"♠":"#e8f4f8","♣":"#e8f4f8","♦":"#ff6666","♥":"#ff6666"}

@dataclass
class Card:
    rank: str
    suit: str

    def __str__(self):
        return f"{self.rank}{self.suit}"

    def value(self, ranks):
        return ranks.index(self.rank) if self.rank in ranks else -1


def make_deck(size: int) -> list[Card]:
    if size == 24:
        ranks = RANKS_24
    elif size == 52:
        ranks = RANKS_52
    else:
        ranks = RANKS  # 36
    deck = [Card(r, s) for s in SUITS for r in ranks]
    random.shuffle(deck)
    return deck


# ─── Цвета ───────────────────────────────────────────────────────
BG       = "#080c10"
BG_TABLE = "#0a1520"
ACCENT   = "#00c8ff"
GREEN    = "#00ff88"
RED      = "#ff4444"
TEXT     = "#c9d8e0"
DIM      = "#3a5060"
CARD_BG  = "#1a2a3a"
CARD_FG  = "#e8f4f8"
BORDER   = "#0f2535"
FONT     = ("Consolas", 11)
FONT_SM  = ("Consolas", 9)
FONT_LG  = ("Consolas", 13, "bold")


# ─── Логика игры ─────────────────────────────────────────────────
class DurakGame:
    def __init__(self, deck_size=36, mode="подкидной"):
        self.deck_size = deck_size
        self.defender_initial_cards = 0    # сколько карт было у защищающегося в начале защиты
        self.mode = mode
        self.ranks = RANKS if deck_size == 36 else (RANKS_24 if deck_size == 24 else RANKS_52)
        self.deck: list[Card] = make_deck(deck_size)
        self.trump_card = self.deck[-1]
        self.trump_suit = self.trump_card.suit
        self.player_hand: list[Card] = []
        self.ai_hand: list[Card] = []
        self.table: list[tuple] = []   # [(attack_card, defend_card or None)]
        self.discard: list[Card] = []
        self.attacker = "player"  # player or ai
        self.stage = "attack"     # attack, defend, done
        self.message = ""
        self.winner = None

        # Deal
        for _ in range(6):
            if self.deck: self.player_hand.append(self.deck.pop(0))
            if self.deck: self.ai_hand.append(self.deck.pop(0))

        # Who goes first — lowest trump
        p_trump = [c for c in self.player_hand if c.suit == self.trump_suit]
        a_trump = [c for c in self.ai_hand if c.suit == self.trump_suit]
        if p_trump and a_trump:
            pv = min(c.value(self.ranks) for c in p_trump)
            av = min(c.value(self.ranks) for c in a_trump)
            self.attacker = "player" if pv < av else "ai"
        elif p_trump:
            self.attacker = "player"
        elif a_trump:
            self.attacker = "ai"
        else:
            self.attacker = random.choice(["player", "ai"])

        self.message = f"Козырь: {self.trump_card}. {'Ваш ход' if self.attacker=='player' else 'ИИ атакует'}."

    def can_attack_with(self, card: Card) -> bool:
        if not self.table:
            return True
        ranks_on_table = {c.rank for pair in self.table for c in pair if c}
        return card.rank in ranks_on_table

    def can_defend(self, attack: Card, defense: Card) -> bool:
        if defense.suit == attack.suit:
            return defense.value(self.ranks) > attack.value(self.ranks)
        if defense.suit == self.trump_suit and attack.suit != self.trump_suit:
            return True
        return False

    def can_transfer(self, card: Card) -> bool:
        """Переводной: карта той же масти и меньшей силы чем атакующая."""
        if self.mode != "переводной":
            return False
        if len(self.table) != 1:
            return False
        atk = self.table[0][0]
        return card.rank == atk.rank

    def player_attack(self, card: Card) -> str:
        if self.stage != "attack" or self.attacker != "player":
            return "Сейчас не ваш ход атаки."
        # Запоминаем число карт ИИ, если это первая атака
        if not self.table:
            self.defender_initial_cards = len(self.ai_hand)
        if len(self.table) >= self.defender_initial_cards:
            return "Нельзя подкинуть больше карт, чем у противника в начале защиты."
        if not self.can_attack_with(card):
            return "Нельзя подкинуть эту карту."
        self.player_hand.remove(card)
        self.table.append((card, None))
        self.stage = "defend"
        self.message = f"Вы атаковали {card}. ИИ отбивается..."
        return ""

    def player_defend(self, defense: Card) -> str:
        if self.stage != "defend" or self.attacker != "ai":
            return "Сейчас не ваш ход защиты."
        # Find undefended attack
        attack = None
        idx = -1
        for i, (atk, dfn) in enumerate(self.table):
            if dfn is None:
                attack = atk
                idx = i
                break
        if attack is None:
            return "Нечего отбивать."

        # Transfer?
        if self.can_transfer(defense):
            self.player_hand.remove(defense)
            # Исходная атака остаётся на столе, добавляем новую карту как атаку
            self.table.append((defense, None))
            self.attacker = "player"          # атакующий не меняется (ИИ)
            self.stage = "defend"         # защищается ИИ
            self.defender_initial_cards = len(self.ai_hand)
            self.message = f"Вы перевели {defense}. ИИ отбивается от двух карт."
            return ""

        if not self.can_defend(attack, defense):
            return f"Нельзя отбить {attack} картой {defense}."
        self.player_hand.remove(defense)
        self.table[idx] = (attack, defense)
        # Check all defended
        if all(d is not None for _, d in self.table):
            self.stage = "attack"
            self.message = "Отбились! Ваша очередь атаковать или подкидывать."
        return ""

    def player_take(self) -> str:
        """Игрок берёт карты."""
        if self.stage != "defend" or self.attacker != "ai":
            return "Нечего брать."
        all_cards = [c for pair in self.table for c in pair if c]
        self.player_hand.extend(all_cards)
        self.table = []
        self.stage = "attack"
        # Attacker stays ai
        self._refill()
        self._check_win()
        self.message = "Вы взяли карты. ИИ снова атакует."
        return ""

    def player_done_attack(self) -> str:
        """Закончить подкидывание (бито)."""
        if self.stage != "attack":
            return ""
        if not self.table:
            return "Сначала атакуйте."
        if any(d is None for _, d in self.table):
            return "ИИ ещё не отбился."
        all_cards = [c for pair in self.table for c in pair if c]
        self.discard.extend(all_cards)
        self.table = []
        self.attacker = "ai"
        self.stage = "attack"
        self._refill()
        self._check_win()
        self.message = "Бито! ИИ атакует."
        return ""

    def ai_turn(self) -> str:
        if self.stage == "attack" and self.attacker == "ai":
            return self._ai_attack()
        elif self.stage == "defend":
            # ИИ защищается, когда защита от игрока (attacker == player) или после перевода (attacker == ai)
            if self.attacker == "player" or self.attacker == "ai":
                return self._ai_defend()
        return ""

    def _ai_attack(self) -> str:
        if not self.table:
            self.defender_initial_cards = len(self.player_hand)
        candidates = [c for c in self.ai_hand if self.can_attack_with(c)]
        if len(self.table) >= self.defender_initial_cards:
            # Завершить атаку
            if self.table:
                all_cards = [c for pair in self.table for c in pair if c]
                self.discard.extend(all_cards)
                self.table = []
            self.attacker = "player"
            self.stage = "attack"
            self._refill()
            self._check_win()
            self.message = "ИИ закончил атаку. Ваш ход."
            return ""
        if not candidates:
            # Закончить атаку
            if self.table:
                all_cards = [c for pair in self.table for c in pair if c]
                self.discard.extend(all_cards)
                self.table = []
            self.attacker = "player"
            self.stage = "attack"
            self._refill()
            self._check_win()
            self.message = "ИИ закончил атаку. Ваш ход."
            return ""
        card = min(candidates, key=lambda c: (
            0 if c.suit != self.trump_suit else 1,
            c.value(self.ranks)
        ))
        self.ai_hand.remove(card)
        self.table.append((card, None))
        self.stage = "defend"
        self.message = f"ИИ атакует {card}. Отбивайтесь или берите."
        return ""

    def _ai_defend(self) -> str:
        # 1. Попытка перевода (только в переводном режиме и если одна атака не отбита)
        if (self.mode == "переводной"
            and len(self.table) == 1
            and self.table[0][1] is None):
            atk = self.table[0][0]
            transfer_candidates = [c for c in self.ai_hand if c.rank == atk.rank]
            if transfer_candidates:
                transfer_card = min(transfer_candidates, key=lambda c: c.value(self.ranks))
                self.ai_hand.remove(transfer_card)
                self.table.append((transfer_card, None))
                self.attacker = "ai"       # ИИ становится атакующим
                self.stage = "defend"      # игрок будет защищаться
                self.defender_initial_cards = len(self.player_hand)  # запомнили карты игрока
                self.message = f"ИИ перевёл {transfer_card}. Отбивайтесь!"
                return ""

        # 2. Обычная защита (если перевод не сделан или невозможен)
        for i in range(len(self.table)):
            atk, dfn = self.table[i]
            if dfn is None:
                # Ищем карты для защиты от этой атаки
                defenders = [
                    c for c in self.ai_hand if self.can_defend(atk, c)
                ]
                if not defenders:
                    # Нечем отбить – ИИ забирает все карты со стола
                    all_cards = [c for pair in self.table for c in pair if c]
                    self.ai_hand.extend(all_cards)
                    self.table = []
                    self.stage = "attack"
                    # атакующим остаётся тот, кто атаковал (после перевода это player)
                    self.attacker = "player" if self.attacker == "player" else "ai"
                    self._refill()
                    self._check_win()
                    self.message = "ИИ взял карты. Атакуйте снова!"
                    return ""
                # Выбираем самую слабую подходящую карту
                defense = min(defenders, key=lambda c: (
                    0 if c.suit != self.trump_suit else 1,
                    c.value(self.ranks)
                ))
                self.ai_hand.remove(defense)
                self.table[i] = (atk, defense)

        # После цикла: если все атаки отбиты
        if all(d is not None for _, d in self.table):
            self.stage = "attack"
            self.message = "Отбились! ИИ может подкинуть."
        return ""

    def _refill(self):
        """Дотянуть до 6 карт."""
        for hand in [self.player_hand, self.ai_hand]:
            while len(hand) < 6 and self.deck:
                hand.append(self.deck.pop(0))

    def _check_win(self):
        if not self.player_hand and not self.deck:
            self.winner = "player"
            self.stage = "done"
        elif not self.ai_hand and not self.deck:
            self.winner = "ai"
            self.stage = "done"


# ─── GUI ─────────────────────────────────────────────────────────
class DurakApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Дурак")
        self.root.configure(bg=BG)
        self.root.geometry("900x680")
        self.game: Optional[DurakGame] = None
        self.selected_card: Optional[Card] = None
        self._build_menu()
        self._player_card_widgets = []  # список кортежей (frame, btn)

    def _build_menu(self):
        self._clear()
        f = tk.Frame(self.root, bg=BG)
        f.pack(expand=True)

        tk.Label(f, text="♠ ДУРАК ♥", font=("Consolas",22,"bold"),
                 fg=ACCENT, bg=BG).pack(pady=(40,20))

        # Mode
        tk.Label(f, text="Режим:", font=FONT, fg=TEXT, bg=BG).pack()
        self._mode = tk.StringVar(value="подкидной")
        for mode in ["подкидной","переводной"]:
            tk.Radiobutton(f, text=mode.capitalize(), variable=self._mode,
                value=mode, font=FONT, fg=TEXT, bg=BG,
                selectcolor=BG, activebackground=BG,
                activeforeground=ACCENT).pack()

        # Deck size
        tk.Label(f, text="Колода:", font=FONT, fg=TEXT, bg=BG).pack(pady=(12,0))
        self._deck_size = tk.IntVar(value=36)
        for size, label in [(24,"24 карты (9-Туз)"), (36,"36 карт (6-Туз)"), (52,"52 карты")]:
            tk.Radiobutton(f, text=label, variable=self._deck_size,
                value=size, font=FONT, fg=TEXT, bg=BG,
                selectcolor=BG, activebackground=BG,
                activeforeground=ACCENT).pack()

        tk.Button(f, text="▶  НАЧАТЬ ИГРУ", font=FONT_LG,
                  fg=BG, bg=ACCENT, bd=0, padx=30, pady=10,
                  cursor="hand2", activebackground=GREEN,
                  command=self._start_game).pack(pady=30)

    def _start_game(self):
        self.game = DurakGame(self._deck_size.get(), self._mode.get())
        self._build_table()
        if self.game.attacker == "ai":
            self.root.after(100, self._ai_move)  # небольшая пауза
        else:
            self._render()  # отрисовать карты и кнопки, если ходит игрок

    def _build_table(self):
        self._clear()

        # AI hand (сохранённые виджеты)
        self._ai_frame = tk.Frame(self.root, bg=BG, pady=8)
        self._ai_frame.pack(fill="x")
        self._ai_label = tk.Label(self._ai_frame, text="", font=FONT, fg=DIM, bg=BG)
        self._ai_label.pack(side="left", padx=10)
        self._ai_card_frames = []  # сюда сохраним рамки рубашек ИИ
        self._deck_label = tk.Label(self._ai_frame, text="", font=FONT_SM, fg=DIM, bg=BG)
        self._deck_label.pack(side="right", padx=10)

        # Info bar
        self._info_frame = tk.Frame(self.root, bg=BG_TABLE, pady=6)
        self._info_frame.pack(fill="x")
        self._info_attacker = tk.Label(self._info_frame, text="", font=FONT_SM, fg=ACCENT, bg=BG_TABLE)
        self._info_attacker.pack(side="left", padx=10)
        self._info_mode = tk.Label(self._info_frame, text="", font=FONT_SM, fg=DIM, bg=BG_TABLE)
        self._info_mode.pack(side="left", padx=10)

        # Table area
        self._table_frame = tk.Frame(self.root, bg=BG_TABLE, height=160)
        self._table_frame.pack(fill="x", padx=8, pady=4)
        self._table_frame.pack_propagate(False)
        self._table_pairs = []  # (pair_frame, attack_widget, defend_widget)

        # Action buttons
        self._btn_frame = tk.Frame(self.root, bg=BG, pady=6)
        self._btn_frame.pack(fill="x")
        self._done_btn = tk.Button(self._btn_frame, text="✓ Бито", font=FONT,
                                   fg=BG, bg=GREEN, bd=0, padx=14, pady=4,
                                   cursor="hand2", command=self._done_attack)
        self._take_btn = tk.Button(self._btn_frame, text="✗ Взять", font=FONT,
                                   fg=BG, bg=RED, bd=0, padx=14, pady=4,
                                   cursor="hand2", command=self._take_cards)
        self._menu_btn = tk.Button(self._btn_frame, text="☰ Меню", font=FONT_SM,
                                   fg=DIM, bg=BG, bd=0, padx=10, pady=4,
                                   cursor="hand2", command=self._build_menu)
        # Кнопки будут упакованы динамически в _render
        self._done_btn.pack(side="left", padx=8)
        self._take_btn.pack(side="left", padx=8)
        self._menu_btn.pack(side="right", padx=8)
        # Player hand
        self._hand_frame = tk.Frame(self.root, bg=BG, pady=8)
        self._hand_frame.pack(fill="x")
        self._hand_label = tk.Label(self._hand_frame, text="Ваши карты:", font=FONT_SM, fg=DIM, bg=BG)
        self._hand_label.pack(side="left", padx=8)
        self._player_card_widgets.clear()

        # Message
        self._msg_label = tk.Label(self.root, text="", font=FONT, fg=ACCENT, bg=BG, wraplength=860)
        self._msg_label.pack(pady=4)

        # Первоначальная отрисовка
        self._render()

    def _render(self):
        if not self.game:
            return
        g = self.game

        # --- AI hand ---
        self._ai_label.config(text=f"ИИ: {len(g.ai_hand)} карт")
        # Обновим рубашки: если количество изменилось
        if len(self._ai_card_frames) != len(g.ai_hand):
            for f in self._ai_card_frames:
                f.destroy()
            self._ai_card_frames.clear()
            for _ in g.ai_hand:
                frame = self._card_widget(self._ai_frame, "?", "#1a2a3a", face_down=True)
                frame.pack(side="left", padx=2)
                self._ai_card_frames.append(frame)
        self._deck_label.config(text=f"Колода: {len(g.deck)} | Козырь: {g.trump_card}")

        # --- Info ---
        attacker_str = "Вы атакуете" if g.attacker == "player" else "ИИ атакует"
        self._info_attacker.config(text=attacker_str)
        self._info_mode.config(text=f"Режим: {g.mode}")

        # --- Table (обновление без мигания) ---
        if len(self._table_pairs) != len(g.table):
            # Количество пар изменилось – пересоздаём все
            for pf, _, _ in self._table_pairs:
                pf.destroy()
            self._table_pairs.clear()
            for atk, dfn in g.table:
                pair_frame = tk.Frame(self._table_frame, bg=BG_TABLE)
                pair_frame.pack(side="left", padx=6, pady=8)
                atk_w = self._card_widget(pair_frame, str(atk), SUIT_COLORS[atk.suit])
                atk_w.pack()
                dfn_w = None
                if dfn:
                    dfn_w = self._card_widget(pair_frame, str(dfn), SUIT_COLORS[dfn.suit])
                    dfn_w.pack(pady=(2,0))
                else:
                    q = tk.Label(pair_frame, text="  ?  ", font=FONT_SM, fg=DIM, bg=BG_TABLE)
                    q.pack()
                    dfn_w = q
                self._table_pairs.append((pair_frame, atk_w, dfn_w))
        else:
            # Проверяем, не изменился ли тип виджета защиты (был "?", стала карта или наоборот)
            need_full_rebuild = False
            for idx, (atk, dfn) in enumerate(g.table):
                pf, atk_w, dfn_w = self._table_pairs[idx]
                if dfn and not isinstance(dfn_w, tk.Frame):
                    need_full_rebuild = True
                    break
                if not dfn and isinstance(dfn_w, tk.Frame):
                    need_full_rebuild = True
                    break
            if need_full_rebuild:
                for pf, _, _ in self._table_pairs:
                    pf.destroy()
                self._table_pairs.clear()
                for atk, dfn in g.table:
                    pair_frame = tk.Frame(self._table_frame, bg=BG_TABLE)
                    pair_frame.pack(side="left", padx=6, pady=8)
                    atk_w = self._card_widget(pair_frame, str(atk), SUIT_COLORS[atk.suit])
                    atk_w.pack()
                    dfn_w = None
                    if dfn:
                        dfn_w = self._card_widget(pair_frame, str(dfn), SUIT_COLORS[dfn.suit])
                        dfn_w.pack(pady=(2,0))
                    else:
                        q = tk.Label(pair_frame, text="  ?  ", font=FONT_SM, fg=DIM, bg=BG_TABLE)
                        q.pack()
                        dfn_w = q
                    self._table_pairs.append((pair_frame, atk_w, dfn_w))
            else:
                # Просто обновляем текст на существующих виджетах
                for idx, (atk, dfn) in enumerate(g.table):
                    pf, atk_w, dfn_w = self._table_pairs[idx]
                    # Атакующая карта
                    if isinstance(atk_w, tk.Frame):
                        inner = atk_w.winfo_children()[0]
                        inner.configure(text=str(atk), fg=SUIT_COLORS[atk.suit])
                    # Защита
                    if dfn:
                        if isinstance(dfn_w, tk.Frame):
                            inner = dfn_w.winfo_children()[0]
                            inner.configure(text=str(dfn), fg=SUIT_COLORS[dfn.suit])
                    else:
                        if isinstance(dfn_w, tk.Label):
                            dfn_w.configure(text="  ?  ")

        # --- Buttons (без скрытия) ---
        # Кнопка "Бито" активна, когда ход игрока, стадия атаки и есть стол
        if g.attacker == "player" and g.stage == "attack" and g.table:
            self._done_btn.configure(state=tk.NORMAL, bg=GREEN, fg=BG)
        else:
            self._done_btn.configure(state=tk.DISABLED, bg="#2a3a4a", fg=DIM)
        # Кнопка "Взять" активна, когда защита игрока
        if g.attacker == "ai" and g.stage == "defend":
            self._take_btn.configure(state=tk.NORMAL, bg=RED, fg=BG)
        else:
            self._take_btn.configure(state=tk.DISABLED, bg="#2a3a4a", fg=DIM)
        # Кнопка "Меню" всегда активна

        # --- Player hand (оптимизировано, как вы сделали) ---
        sorted_hand = sorted(g.player_hand, key=lambda c: (
            0 if c.suit != g.trump_suit else 1, c.value(g.ranks)
        ))
        if len(sorted_hand) != len(self._player_card_widgets):
            # Удаляем старые
            for f, _, _ in self._player_card_widgets:
                f.destroy()
            self._player_card_widgets.clear()
            for card in sorted_hand:
                selected = card == self.selected_card
                frame = self._card_widget(self._hand_frame, str(card), SUIT_COLORS[card.suit],
                                          selected=selected, clickable=True)
                inner_btn = frame.winfo_children()[0]
                inner_btn.bind("<Button-1>", lambda e, c=card: self._select_card(c))
                frame.pack(side="left", padx=3)
                self._player_card_widgets.append((frame, inner_btn, card))
        else:
            for i, card in enumerate(sorted_hand):
                frame, btn, _ = self._player_card_widgets[i]
                selected = (card == self.selected_card)
                frame.configure(bg=ACCENT if selected else BORDER)
                btn.configure(text=str(card), fg=SUIT_COLORS[card.suit])
                btn.unbind("<Button-1>")
                btn.bind("<Button-1>", lambda e, c=card: self._select_card(c))
                self._player_card_widgets[i] = (frame, btn, card)

        # --- Message ---
        self._msg_label.config(text=g.message)

        # --- Win ---
        if g.winner:
            win_msg = "🎉 Вы победили! ИИ — дурак!" if g.winner=="player" else "😅 ИИ победил. Вы — дурак!"
            self._msg_label.config(text=win_msg, fg=GREEN if g.winner=="player" else RED)

    def _card_widget(self, parent, text, color, face_down=False, selected=False, clickable=False):
        bg = "#0d1a24" if face_down else ("#1e3a4a" if selected else CARD_BG)
        border_color = ACCENT if selected else BORDER
        f = tk.Frame(parent, bg=border_color, padx=1, pady=1)
        kw = dict(text=text if not face_down else "🂠",
                  font=FONT, fg=color if not face_down else DIM,
                  bg=bg, width=4, height=2,
                  relief="flat", bd=0)
        if clickable:
            w = tk.Button(f, **kw, cursor="hand2",
                          activebackground="#1e3a4a", activeforeground=color)
        else:
            w = tk.Label(f, **kw)
        w.pack()
        return f

    def _select_card(self, card: Card):

        if not self.game or self.game.stage == "done":
            return
        g = self.game
        print(f"Clicked {card}, attacker={g.attacker}, stage={g.stage}")
        # ---- Атака игрока ----
        if g.attacker == "player" and g.stage == "attack":
            err = g.player_attack(card)
            if err:
                self._msg_label.config(text=err, fg=RED)
                return
            self.selected_card = None
            self._render()
            # Важно: после player_attack стадия должна стать "defend" и attacker = "ai"
            # После атаки игрока ход всегда переходит к ИИ для защиты
            self.root.after(800, self._ai_move)
            # Иначе (если игра окончена) ничего не делаем

        # ---- Защита игрока (выбор карты) ----
        elif g.attacker == "ai" and g.stage == "defend":
            # Первый клик – выбор карты, второй – отмена выбора
            if self.selected_card == card:
                self.selected_card = None
                self._render()
                return
            # Выбираем карту и сразу пробуем защититься
            self.selected_card = card
            self._render()
            err = g.player_defend(card)
            if err:
                self._msg_label.config(text=err, fg=RED)
                self.selected_card = None
                self._render()
            else:
                self.selected_card = None
                self._render()
                # После успешной защиты ход может перейти обратно к ИИ
                # Если после защиты ход снова у ИИ (атака или защита через перевод)
                if g.attacker == "ai" and g.stage == "attack":
                    self.root.after(800, self._ai_move)
                elif g.attacker == "player" and g.stage == "defend":
                    # Произошёл перевод – ИИ должен защищаться
                    self.root.after(800, self._ai_move)

    def _take_cards(self):
        if not self.game: return
        err = self.game.player_take()
        if err:
            self._msg_label.config(text=err, fg=RED)
            return
        self._render()
        self.root.after(800, self._ai_move)

    def _done_attack(self):
        if not self.game: return
        err = self.game.player_done_attack()
        if err:
            self._msg_label.config(text=err, fg=RED)
            return
        self._render()
        self.root.after(800, self._ai_move)

    def _ai_move(self):
        if not self.game or self.game.stage == "done":
            return
        self.game.ai_turn()  # ИИ делает ровно одно действие (атака/защита)
        self._render()
        # Если после этого ход опять принадлежит ИИ — продолжаем через паузу
        if self.game.attacker == "ai" and self.game.stage == "attack":
            self.root.after(600, self._ai_move)

    def _clear(self):
        for w in self.root.winfo_children():
            w.destroy()


def main():
    root = tk.Tk()
    app = DurakApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
