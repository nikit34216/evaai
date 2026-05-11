"""
durak.py — Игра в Дурака (подкидной и переводной).
Запуск: py -3.12 C:\jarvis\durak.py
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
            self.table = [(defense, None)]
            self.attacker = "ai"
            self.stage = "defend"
            self.message = f"Вы перевели {defense}. ИИ отбивается..."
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
        """ИИ делает ход."""
        if self.stage == "attack" and self.attacker == "ai":
            return self._ai_attack()
        elif self.stage == "defend" and self.attacker == "player":
            return self._ai_defend()
        return ""

    def _ai_attack(self) -> str:
        candidates = [c for c in self.ai_hand if self.can_attack_with(c)]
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
        # ИИ атакует наименьшей картой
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
        # Find undefended
        for i, (atk, dfn) in enumerate(self.table):
            if dfn is None:
                # Find best defense
                defenders = [
                    c for c in self.ai_hand if self.can_defend(atk, c)
                ]
                if not defenders:
                    # ИИ берёт
                    all_cards = [c for pair in self.table for c in pair if c]
                    self.ai_hand.extend(all_cards)
                    self.table = []
                    self.stage = "attack"
                    self._refill()
                    self._check_win()
                    self.message = "ИИ взял карты. Атакуйте снова!"
                    return ""
                # Defend with minimum
                defense = min(defenders, key=lambda c: (
                    0 if c.suit != self.trump_suit else 1,
                    c.value(self.ranks)
                ))
                self.ai_hand.remove(defense)
                self.table[i] = (atk, defense)
                break

        if all(d is not None for _, d in self.table):
            self.stage = "attack"
            self.attacker = "ai"
            self.message = "ИИ отбился! ИИ продолжает атаку."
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
            self.root.after(800, self._ai_move)

    def _build_table(self):
        self._clear()
        # Top: AI hand
        self._ai_frame = tk.Frame(self.root, bg=BG, pady=8)
        self._ai_frame.pack(fill="x")

        # Info bar
        self._info_frame = tk.Frame(self.root, bg=BG_TABLE, pady=6)
        self._info_frame.pack(fill="x")

        # Table area
        self._table_frame = tk.Frame(self.root, bg=BG_TABLE, height=160)
        self._table_frame.pack(fill="x", padx=8, pady=4)
        self._table_frame.pack_propagate(False)

        # Action buttons
        self._btn_frame = tk.Frame(self.root, bg=BG, pady=6)
        self._btn_frame.pack(fill="x")

        # Player hand
        self._hand_frame = tk.Frame(self.root, bg=BG, pady=8)
        self._hand_frame.pack(fill="x")

        # Message
        self._msg_label = tk.Label(self.root, text="", font=FONT,
                                    fg=ACCENT, bg=BG, wraplength=860)
        self._msg_label.pack(pady=4)

        self._render()

    def _render(self):
        if not self.game:
            return
        g = self.game

        # AI hand
        for w in self._ai_frame.winfo_children(): w.destroy()
        tk.Label(self._ai_frame, text=f"ИИ: {len(g.ai_hand)} карт",
                 font=FONT, fg=DIM, bg=BG).pack(side="left", padx=10)
        for _ in g.ai_hand:
            self._card_widget(self._ai_frame, "?", "#1a2a3a", face_down=True).pack(side="left", padx=2)
        # Deck count
        tk.Label(self._ai_frame,
                 text=f"Колода: {len(g.deck)} | Козырь: {g.trump_card}",
                 font=FONT_SM, fg=DIM, bg=BG).pack(side="right", padx=10)

        # Info
        for w in self._info_frame.winfo_children(): w.destroy()
        attacker_str = "Вы атакуете" if g.attacker == "player" else "ИИ атакует"
        tk.Label(self._info_frame, text=attacker_str, font=FONT_SM,
                 fg=ACCENT, bg=BG_TABLE).pack(side="left", padx=10)
        tk.Label(self._info_frame, text=f"Режим: {g.mode}",
                 font=FONT_SM, fg=DIM, bg=BG_TABLE).pack(side="left", padx=10)

        # Table
        for w in self._table_frame.winfo_children(): w.destroy()
        for atk, dfn in g.table:
            pair_frame = tk.Frame(self._table_frame, bg=BG_TABLE)
            pair_frame.pack(side="left", padx=6, pady=8)
            self._card_widget(pair_frame, str(atk), SUIT_COLORS[atk.suit]).pack()
            if dfn:
                self._card_widget(pair_frame, str(dfn), SUIT_COLORS[dfn.suit]).pack(pady=(2,0))
            else:
                tk.Label(pair_frame, text="  ?  ", font=FONT_SM,
                         fg=DIM, bg=BG_TABLE).pack()

        # Buttons
        for w in self._btn_frame.winfo_children(): w.destroy()
        if g.attacker == "player" and g.stage == "attack" and g.table:
            tk.Button(self._btn_frame, text="✓ Бито", font=FONT,
                      fg=BG, bg=GREEN, bd=0, padx=14, pady=4,
                      cursor="hand2", command=self._done_attack).pack(side="left", padx=8)
        if g.attacker == "ai" and g.stage == "defend":
            tk.Button(self._btn_frame, text="✗ Взять", font=FONT,
                      fg=BG, bg=RED, bd=0, padx=14, pady=4,
                      cursor="hand2", command=self._take_cards).pack(side="left", padx=8)
        tk.Button(self._btn_frame, text="☰ Меню", font=FONT_SM,
                  fg=DIM, bg=BG, bd=0, padx=10, pady=4,
                  cursor="hand2", command=self._build_menu).pack(side="right", padx=8)

        # Player hand
        for w in self._hand_frame.winfo_children(): w.destroy()
        tk.Label(self._hand_frame, text="Ваши карты:", font=FONT_SM,
                 fg=DIM, bg=BG).pack(side="left", padx=8)
        for card in sorted(g.player_hand, key=lambda c: (
            0 if c.suit != g.trump_suit else 1, c.value(g.ranks)
        )):
            selected = card == self.selected_card
            btn = self._card_widget(
                self._hand_frame, str(card), SUIT_COLORS[card.suit],
                selected=selected, clickable=True
            )
            btn.config(command=lambda c=card: self._select_card(c))
            btn.pack(side="left", padx=3)

        # Message
        self._msg_label.config(text=g.message)

        # Check win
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

        if g.attacker == "player" and g.stage == "attack":
            err = g.player_attack(card)
            if err:
                self._msg_label.config(text=err, fg=RED)
                return
            self.selected_card = None
            self._render()
            # AI defends
            self.root.after(800, self._ai_move)

        elif g.attacker == "ai" and g.stage == "defend":
            if self.selected_card == card:
                self.selected_card = None
                self._render()
            else:
                self.selected_card = card
                self._render()
                # Try to defend
                err = g.player_defend(card)
                if err:
                    self._msg_label.config(text=err, fg=RED)
                    self.selected_card = None
                    self._render()
                else:
                    self.selected_card = None
                    self._render()
                    if g.stage == "attack" and g.attacker == "ai":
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
        g = self.game
        if g.attacker == "ai":
            g.ai_turn()
            self._render()
            if g.stage == "defend" and g.attacker == "ai":
                self.root.after(600, self._ai_move)
        elif g.attacker == "player" and g.stage == "defend":
            # AI needs to respond to player attack — not applicable
            pass

    def _clear(self):
        for w in self.root.winfo_children():
            w.destroy()


def main():
    root = tk.Tk()
    app = DurakApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
