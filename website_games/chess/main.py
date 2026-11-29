"""Chess for pygame - a complete game of chess.

Play two players on one computer, or play the computer at three levels (EASY / MEDIUM / HARD).
All the rules are in: check, checkmate, stalemate, castling, en passant, promotion, and draws by repetition,
the fifty-move rule and insufficient material. Click a piece (or drag it) to move. Undo, hint, flip the board,
review the game move by move, and save it as a PGN file. All the graphics and sounds are made by the code (no files needed).

  python chess_game.py          (needs:  pip install pygame)

Keys: U undo   F flip board   H hint   N new game   S save PGN   M sound   T board colours   Left/Right/Home/End review   Esc menu

Also: PUZZLES (pick "puzzles" on the menu: find the checkmate in 1 or 2 moves), a CHESS CLOCK (3, 5 or 10 minutes each),
and ROBOT pieces (pick "robot" under PIECES on the menu).
"""
# ---- (website version) keep .json save files in the browser, so progress is still there next visit ----
import asyncio
import sys as _web_sys
if _web_sys.platform == "emscripten":
    import builtins as _web_b, io as _web_io, os as _web_os
    try:
        import platform as _web_pf
        _web_ls = _web_pf.window.localStorage
    except Exception:
        _web_ls = None
    if _web_ls is not None:
        _web_open, _web_exists = _web_b.open, _web_os.path.exists

        def _web_key(p):
            return "copper-cloud:chess:" + _web_os.path.basename(str(p))

        class _WebSaveFile(_web_io.StringIO):
            def __init__(self, path):
                super().__init__()
                self._web_path = path

            def close(self):
                if not self.closed:
                    _web_ls.setItem(_web_key(self._web_path), self.getvalue())
                super().close()

        def _web_open_file(path, mode="r", *a, **k):
            if isinstance(path, str) and path.endswith(".json") and "b" not in mode:
                if "w" in mode or "a" in mode:
                    return _WebSaveFile(path)
                v = _web_ls.getItem(_web_key(path))
                if v is None:
                    raise FileNotFoundError(path)
                return _web_io.StringIO(str(v))
            return _web_open(path, mode, *a, **k)

        def _web_path_exists(p):
            if isinstance(p, str) and p.endswith(".json"):
                return _web_ls.getItem(_web_key(p)) is not None
            return _web_exists(p)
        _web_b.open = _web_open_file
        _web_os.path.exists = _web_path_exists
# ---- (end of the website part) ----
import os
import sys
import math
import time
import random
import threading

import pygame


# ===========================================================================
# THE CHESS ENGINE: the board, every rule of chess, and the computer player
# ===========================================================================
EMPTY, PAWN, KNIGHT, BISHOP, ROOK, QUEEN, KING = 0, 1, 2, 3, 4, 5, 6
WHITE, BLACK = 1, -1
LETTER = {PAWN: "P", KNIGHT: "N", BISHOP: "B", ROOK: "R", QUEEN: "Q", KING: "K"}
FROM_LETTER = {v: k for k, v in LETTER.items()}
START_FEN = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
CASTLE_WK, CASTLE_WQ, CASTLE_BK, CASTLE_BQ = 1, 2, 4, 8
# Squares are numbered 0-63: a1 = 0, b1 = 1 ... h1 = 7, a2 = 8 ... h8 = 63.  A piece is a number: white = +1..+6, black = -1..-6.
# A move is a tuple (from_square, to_square, promotion_piece_type or 0).


def sq_name(s):
    return "abcdefgh"[s & 7] + str((s >> 3) + 1)


def name_sq(n):
    return (int(n[1]) - 1) * 8 + "abcdefgh".index(n[0])


KNIGHT_T = [[] for _ in range(64)]
KING_T = [[] for _ in range(64)]
RAYS_DIAG = [[] for _ in range(64)]
RAYS_ORTH = [[] for _ in range(64)]
PAWN_ATTACKERS = {WHITE: [[] for _ in range(64)], BLACK: [[] for _ in range(64)]}   # the squares a pawn of that colour would have to stand on to attack this one
for _s in range(64):
    _r, _f = divmod(_s, 8)
    for _dr, _df in ((1, 2), (2, 1), (-1, 2), (-2, 1), (1, -2), (2, -1), (-1, -2), (-2, -1)):
        if 0 <= _r + _dr < 8 and 0 <= _f + _df < 8:
            KNIGHT_T[_s].append((_r + _dr) * 8 + _f + _df)
    for _dr in (-1, 0, 1):
        for _df in (-1, 0, 1):
            if (_dr or _df) and 0 <= _r + _dr < 8 and 0 <= _f + _df < 8:
                KING_T[_s].append((_r + _dr) * 8 + _f + _df)
    for _table, _dirs in ((RAYS_DIAG, ((1, 1), (1, -1), (-1, 1), (-1, -1))), (RAYS_ORTH, ((1, 0), (-1, 0), (0, 1), (0, -1)))):
        for _dr, _df in _dirs:
            _ray, _rr, _ff = [], _r + _dr, _f + _df
            while 0 <= _rr < 8 and 0 <= _ff < 8:
                _ray.append(_rr * 8 + _ff)
                _rr, _ff = _rr + _dr, _ff + _df
            if _ray:
                _table[_s].append(_ray)
    for _df in (-1, 1):
        if 0 <= _f + _df < 8:
            if _r - 1 >= 0:
                PAWN_ATTACKERS[WHITE][_s].append((_r - 1) * 8 + _f + _df)
            if _r + 1 < 8:
                PAWN_ATTACKERS[BLACK][_s].append((_r + 1) * 8 + _f + _df)
CASTLE_MASK = [0] * 64                       # which castling rights are lost when a move touches this square
CASTLE_MASK[0], CASTLE_MASK[4], CASTLE_MASK[7] = CASTLE_WQ, CASTLE_WK | CASTLE_WQ, CASTLE_WK
CASTLE_MASK[56], CASTLE_MASK[60], CASTLE_MASK[63] = CASTLE_BQ, CASTLE_BK | CASTLE_BQ, CASTLE_BK


class Board:
    """The position: where every piece is, whose turn it is, castling rights, the en passant square and the move counters."""
    __slots__ = ("b", "turn", "castling", "ep", "halfmove", "fullmove", "kpos")

    def __init__(self, fen=START_FEN):
        self.set_fen(fen)

    # ---- reading and writing positions (FEN is the standard text format) ----
    def set_fen(self, fen):
        parts = fen.split()
        if len(parts) < 4:
            raise ValueError("a FEN needs at least 4 parts")
        rows = parts[0].split("/")
        if len(rows) != 8:
            raise ValueError("a FEN needs 8 ranks")
        self.b = [0] * 64
        self.kpos = [-1, -1]
        for i, row in enumerate(rows):
            r, f = 7 - i, 0
            for ch in row:
                if ch.isdigit():
                    f += int(ch)
                else:
                    t = FROM_LETTER[ch.upper()]
                    self.b[r * 8 + f] = t if ch.isupper() else -t
                    if t == KING:
                        self.kpos[0 if ch.isupper() else 1] = r * 8 + f
                    f += 1
            if f != 8:
                raise ValueError("bad rank in FEN: " + row)
        if self.kpos[0] < 0 or self.kpos[1] < 0:
            raise ValueError("each side needs a king")
        self.turn = WHITE if parts[1] == "w" else BLACK
        self.castling = 0
        for ch in parts[2]:
            self.castling |= {"K": CASTLE_WK, "Q": CASTLE_WQ, "k": CASTLE_BK, "q": CASTLE_BQ}.get(ch, 0)
        self.ep = -1 if parts[3] == "-" else name_sq(parts[3])
        self.halfmove = int(parts[4]) if len(parts) > 4 else 0
        self.fullmove = int(parts[5]) if len(parts) > 5 else 1

    def fen(self):
        rows = []
        for r in range(7, -1, -1):
            row, empty = "", 0
            for f in range(8):
                p = self.b[r * 8 + f]
                if p == 0:
                    empty += 1
                else:
                    if empty:
                        row, empty = row + str(empty), 0
                    row += LETTER[abs(p)] if p > 0 else LETTER[-p].lower()
            rows.append(row + (str(empty) if empty else ""))
        c = "".join(ch for bit, ch in ((CASTLE_WK, "K"), (CASTLE_WQ, "Q"), (CASTLE_BK, "k"), (CASTLE_BQ, "q")) if self.castling & bit) or "-"
        return f"{'/'.join(rows)} {'w' if self.turn == WHITE else 'b'} {c} {sq_name(self.ep) if self.ep >= 0 else '-'} {self.halfmove} {self.fullmove}"

    def copy(self):
        c = Board.__new__(Board)
        c.b, c.turn, c.castling, c.ep, c.halfmove, c.fullmove, c.kpos = self.b[:], self.turn, self.castling, self.ep, self.halfmove, self.fullmove, self.kpos[:]
        return c

    def key(self):
        """What makes two positions 'the same' for the threefold-repetition rule."""
        return (tuple(self.b), self.turn, self.castling, self.ep if self._ep_capturable() else -1)

    def _ep_capturable(self):
        if self.ep < 0:
            return False
        for s in PAWN_ATTACKERS[-self.turn][self.ep]:               # (an en passant square only counts if a pawn could really take there)
            if self.b[s] == self.turn * PAWN:
                return True
        return False

    # ---- attacks and check ----
    def attacked(self, s, by):
        """Is square s attacked by any piece of colour `by`?"""
        b = self.b
        for q in PAWN_ATTACKERS[by][s]:
            if b[q] == by:
                return True
        n, k = by * KNIGHT, by * KING
        for q in KNIGHT_T[s]:
            if b[q] == n:
                return True
        for q in KING_T[s]:
            if b[q] == k:
                return True
        bi, qu, ro = by * BISHOP, by * QUEEN, by * ROOK
        for ray in RAYS_DIAG[s]:
            for q in ray:
                p = b[q]
                if p:
                    if p == bi or p == qu:
                        return True
                    break
        for ray in RAYS_ORTH[s]:
            for q in ray:
                p = b[q]
                if p:
                    if p == ro or p == qu:
                        return True
                    break
        return False

    def in_check(self, color=None):
        color = self.turn if color is None else color
        return self.attacked(self.kpos[0 if color == WHITE else 1], -color)

    # ---- generating moves ----
    def pseudo_moves(self, captures_only=False):
        """Every move that follows the piece movement rules (some may leave your own king in check: make() + a king check weeds those out)."""
        b, turn, moves = self.b, self.turn, []
        ep = self.ep
        for s in range(64):
            p = b[s]
            if p == 0 or (p > 0) != (turn > 0):
                continue
            t = p if p > 0 else -p
            if t == PAWN:
                fwd = 8 * turn
                promo_rank = 7 if turn > 0 else 0
                to = s + fwd
                if b[to] == 0:
                    if (to >> 3) == promo_rank:
                        moves.extend(((s, to, QUEEN), (s, to, ROOK), (s, to, BISHOP), (s, to, KNIGHT)))
                    elif not captures_only:
                        moves.append((s, to, 0))
                        if (s >> 3) == (1 if turn > 0 else 6) and b[to + fwd] == 0:
                            moves.append((s, to + fwd, 0))
                f = s & 7
                for df in (-1, 1):
                    if 0 <= f + df < 8:
                        to2 = to + df
                        q = b[to2]
                        if q and (q > 0) != (turn > 0):
                            if (to2 >> 3) == promo_rank:
                                moves.extend(((s, to2, QUEEN), (s, to2, ROOK), (s, to2, BISHOP), (s, to2, KNIGHT)))
                            else:
                                moves.append((s, to2, 0))
                        elif q == 0 and to2 == ep:
                            moves.append((s, to2, 0))
            elif t == KNIGHT:
                for to in KNIGHT_T[s]:
                    q = b[to]
                    if q == 0:
                        if not captures_only:
                            moves.append((s, to, 0))
                    elif (q > 0) != (turn > 0):
                        moves.append((s, to, 0))
            elif t == KING:
                for to in KING_T[s]:
                    q = b[to]
                    if q == 0:
                        if not captures_only:
                            moves.append((s, to, 0))
                    elif (q > 0) != (turn > 0):
                        moves.append((s, to, 0))
                if not captures_only:
                    self._castling_moves(s, moves)
            else:
                rays = (RAYS_DIAG[s] if t == BISHOP else RAYS_ORTH[s] if t == ROOK else RAYS_DIAG[s] + RAYS_ORTH[s])
                for ray in rays:
                    for to in ray:
                        q = b[to]
                        if q == 0:
                            if not captures_only:
                                moves.append((s, to, 0))
                        else:
                            if (q > 0) != (turn > 0):
                                moves.append((s, to, 0))
                            break
        return moves

    def _castling_moves(self, s, moves):
        b, turn, c = self.b, self.turn, self.castling
        if turn == WHITE and s == 4:
            if c & CASTLE_WK and b[5] == 0 and b[6] == 0 and b[7] == ROOK and not self.attacked(4, BLACK) and not self.attacked(5, BLACK) and not self.attacked(6, BLACK):
                moves.append((4, 6, 0))
            if c & CASTLE_WQ and b[1] == 0 and b[2] == 0 and b[3] == 0 and b[0] == ROOK and not self.attacked(4, BLACK) and not self.attacked(3, BLACK) and not self.attacked(2, BLACK):
                moves.append((4, 2, 0))
        elif turn == BLACK and s == 60:
            if c & CASTLE_BK and b[61] == 0 and b[62] == 0 and b[63] == -ROOK and not self.attacked(60, WHITE) and not self.attacked(61, WHITE) and not self.attacked(62, WHITE):
                moves.append((60, 62, 0))
            if c & CASTLE_BQ and b[57] == 0 and b[58] == 0 and b[59] == 0 and b[56] == -ROOK and not self.attacked(60, WHITE) and not self.attacked(59, WHITE) and not self.attacked(58, WHITE):
                moves.append((60, 58, 0))

    # ---- making and unmaking moves ----
    def make(self, m):
        """Play a move on the board. Returns what unmake() needs to take it back."""
        frm, to, promo = m
        b = self.b
        piece = b[frm]
        color = 1 if piece > 0 else -1
        t = piece if piece > 0 else -piece
        captured, cap_sq = b[to], to
        undo = (piece, captured, cap_sq, self.castling, self.ep, self.halfmove)
        ep_old = self.ep
        self.ep = -1
        if t == PAWN:
            if to == ep_old and captured == 0 and (frm & 7) != (to & 7):          # en passant: the captured pawn is beside us, not on the target square
                cap_sq = to - 8 * color
                captured = b[cap_sq]
                b[cap_sq] = 0
                undo = (piece, captured, cap_sq, undo[3], undo[4], undo[5])
            elif to - frm == 16 or frm - to == 16:
                self.ep = (frm + to) // 2
            b[to] = promo * color if promo else piece
        else:
            b[to] = piece
            if t == KING:
                self.kpos[0 if color == WHITE else 1] = to
                if to - frm == 2:                                                  # castling: bring the rook across
                    b[frm + 1], b[frm + 3] = b[frm + 3], 0
                elif frm - to == 2:
                    b[frm - 1], b[frm - 4] = b[frm - 4], 0
        b[frm] = 0
        self.castling &= ~(CASTLE_MASK[frm] | CASTLE_MASK[to])
        self.halfmove = 0 if (t == PAWN or captured) else self.halfmove + 1
        if self.turn == BLACK:
            self.fullmove += 1
        self.turn = -self.turn
        return undo

    def unmake(self, m, undo):
        frm, to, promo = m
        piece, captured, cap_sq, self.castling, self.ep, self.halfmove = undo
        b = self.b
        self.turn = -self.turn
        if self.turn == BLACK:
            self.fullmove -= 1
        color = 1 if piece > 0 else -1
        b[frm] = piece
        b[to] = 0
        b[cap_sq] = captured
        t = piece if piece > 0 else -piece
        if t == KING:
            self.kpos[0 if color == WHITE else 1] = frm
            if to - frm == 2:
                b[frm + 3], b[frm + 1] = b[frm + 1], 0
            elif frm - to == 2:
                b[frm - 4], b[frm - 1] = b[frm - 1], 0

    def legal_moves(self):
        moves, color = [], self.turn
        ki = 0 if color == WHITE else 1
        for m in self.pseudo_moves():
            u = self.make(m)
            if not self.attacked(self.kpos[ki], -color):
                moves.append(m)
            self.unmake(m, u)
        return moves

    def perft(self, depth):
        """Count the positions reachable in `depth` moves (used to prove the move generator is exactly right)."""
        if depth == 0:
            return 1
        total, color = 0, self.turn
        ki = 0 if color == WHITE else 1
        for m in self.pseudo_moves():
            u = self.make(m)
            if not self.attacked(self.kpos[ki], -color):
                total += 1 if depth == 1 else self.perft(depth - 1)
            self.unmake(m, u)
        return total

    # ---- game-ending conditions ----
    def insufficient_material(self):
        minors, bishops_sq = [], []
        for s in range(64):
            p = abs(self.b[s])
            if p in (PAWN, ROOK, QUEEN):
                return False
            if p in (KNIGHT, BISHOP):
                minors.append(p)
                if p == BISHOP:
                    bishops_sq.append((s & 7) + (s >> 3))
        if len(minors) <= 1:
            return True                                                            # K v K, K+minor v K
        if all(p == BISHOP for p in minors) and len({x & 1 for x in bishops_sq}) == 1:
            return True                                                            # only bishops, all on the same colour squares
        return False

    # ---- move notation ----
    def san(self, m, legal=None):
        """The move in standard algebraic notation: Nf3, exd5, O-O, e8=Q+ ..."""
        frm, to, promo = m
        piece = self.b[frm]
        t = abs(piece)
        if t == KING and abs((to & 7) - (frm & 7)) == 2:
            text = "O-O" if to > frm else "O-O-O"
        else:
            capture = self.b[to] != 0 or (t == PAWN and (frm & 7) != (to & 7))
            if t == PAWN:
                text = ("abcdefgh"[frm & 7] + "x" if capture else "") + sq_name(to) + ("=" + LETTER[promo] if promo else "")
            else:
                legal = legal if legal is not None else self.legal_moves()
                others = [o for o in legal if o[1] == to and o[0] != frm and abs(self.b[o[0]]) == t]
                dis = ""
                if others:
                    if all((o[0] & 7) != (frm & 7) for o in others):
                        dis = "abcdefgh"[frm & 7]
                    elif all((o[0] >> 3) != (frm >> 3) for o in others):
                        dis = str((frm >> 3) + 1)
                    else:
                        dis = sq_name(frm)
                text = LETTER[t] + dis + ("x" if capture else "") + sq_name(to)
        u = self.make(m)
        if self.in_check():
            text += "#" if not self.legal_moves() else "+"
        self.unmake(m, u)
        return text

    def parse_san(self, text):
        """Find the legal move written like 'Nf3' / 'exd5' / 'O-O' / 'e8=Q' (None if there isn't one)."""
        want = text.replace("+", "").replace("#", "").replace("!", "").replace("?", "").replace("0", "O")
        legal = self.legal_moves()
        for m in legal:
            if self.san(m, legal).replace("+", "").replace("#", "") == want:
                return m
        return None


# ===========================================================================
# THE GAME: history, undo, game-over detection, captured pieces, PGN
# ===========================================================================
PIECE_VALUE = {PAWN: 100, KNIGHT: 320, BISHOP: 330, ROOK: 500, QUEEN: 900, KING: 0}


class ChessGame:
    """A whole game of chess: the board plus every move played so far (so you can undo, review and save it)."""

    def __init__(self, fen=START_FEN):
        self.start_fen = fen
        self.board = Board(fen)
        self.moves = []            # (move, san, captured piece, piece moved)
        self.undos = []            # what Board.unmake needs for each move
        self.snapshots = [self.board.b[:]]     # the board after 0, 1, 2 ... moves (for reviewing the game)
        self.keys = [self.board.key()]
        self.result = None         # set by finish(): ("checkmate", WHITE), ("resign", BLACK), ("draw", "agreement") ...

    @property
    def turn(self):
        return self.board.turn

    def legal_moves(self):
        return self.board.legal_moves()

    def moves_from(self, s):
        return [m for m in self.board.legal_moves() if m[0] == s]

    def push(self, move):
        """Play a legal move. Returns its notation (SAN)."""
        legal = self.board.legal_moves()
        if move not in legal:
            raise ValueError(f"illegal move {move}")
        san = self.board.san(move, legal)
        frm, to, promo = move
        piece = self.board.b[frm]
        captured = self.board.b[to]
        if captured == 0 and abs(piece) == PAWN and (frm & 7) != (to & 7):
            captured = -piece                                      # en passant
        self.undos.append(self.board.make(move))
        self.moves.append((move, san, captured, piece))
        self.snapshots.append(self.board.b[:])
        self.keys.append(self.board.key())
        self.result = None
        return san

    def pop(self):
        """Take back the last move (returns it, or None if there is none)."""
        if not self.moves:
            return None
        move = self.moves.pop()
        self.board.unmake(move[0], self.undos.pop())
        self.snapshots.pop()
        self.keys.pop()
        self.result = None
        return move

    def clone(self):
        """A copy that can be handed to the computer player's thread without it touching the game on screen."""
        c = ChessGame.__new__(ChessGame)
        c.start_fen, c.board, c.moves, c.undos = self.start_fen, self.board.copy(), list(self.moves), []
        c.snapshots, c.keys, c.result = [], list(self.keys), self.result
        return c

    def repetitions(self):
        return self.keys.count(self.keys[-1])

    def status(self):
        """None while the game goes on, otherwise ('checkmate', winner) / ('stalemate', 0) / ('draw', reason)."""
        if self.result is not None:
            return self.result
        if not self.board.legal_moves():
            return ("checkmate", -self.board.turn) if self.board.in_check() else ("stalemate", 0)
        if self.board.insufficient_material():
            return ("draw", "insufficient material")
        if self.repetitions() >= 3:
            return ("draw", "threefold repetition")
        if self.board.halfmove >= 100:
            return ("draw", "fifty-move rule")
        return None

    def finish(self, kind, who):
        """The game ends by resignation or by agreement."""
        self.result = (kind, who)

    def captured(self):
        """(pieces white has captured, pieces black has captured), each sorted most valuable first."""
        white, black = [], []
        for move, san, cap, piece in self.moves:
            if cap:
                (white if piece > 0 else black).append(abs(cap))
        return sorted(white, key=lambda t: -PIECE_VALUE[t]), sorted(black, key=lambda t: -PIECE_VALUE[t])

    def material_balance(self):
        """Positive = white is ahead (in pawns), counting promotions."""
        total = 0
        for p in self.board.b:
            if p and abs(p) != KING:
                total += PIECE_VALUE[abs(p)] * (1 if p > 0 else -1)
        return total / 100.0

    def result_text(self):
        st = self.status()
        if st is None:
            return "*"
        kind, who = st
        if kind in ("checkmate", "resign", "time"):
            return "1-0" if who == WHITE else "0-1"
        return "1/2-1/2"

    def pgn(self, white="White", black="Black", date=None):
        date = date or time.strftime("%Y.%m.%d")
        head = [f'[Event "Casual game"]', f'[Site "Chess for pygame"]', f'[Date "{date}"]', f'[Round "-"]', f'[White "{white}"]', f'[Black "{black}"]', f'[Result "{self.result_text()}"]']
        if self.start_fen != START_FEN:
            head += ['[SetUp "1"]', f'[FEN "{self.start_fen}"]']
        first_black = Board(self.start_fen).turn == BLACK
        parts, n = [], Board(self.start_fen).fullmove
        for i, (move, san, cap, piece) in enumerate(self.moves):
            white_move = (i % 2 == 0) != first_black
            if white_move:
                parts.append(f"{n}. {san}")
            else:
                parts.append((f"{n}... " if i == 0 else "") + san)
                n += 1
        text = " ".join(parts) + " " + self.result_text()
        lines, line = [], ""
        for word in text.split():                                  # (PGN lines are at most about 80 characters)
            if len(line) + len(word) + 1 > 80:
                lines.append(line)
                line = word
            else:
                line = (line + " " + word).strip()
        lines.append(line)
        return "\n".join(head) + "\n\n" + "\n".join(lines) + "\n"


# ===========================================================================
# THE COMPUTER PLAYER: a search that looks ahead, with a small opening book
# ===========================================================================
MATE = 100000
INF = 10 ** 9
_PST = {
    PAWN: [0, 0, 0, 0, 0, 0, 0, 0, 50, 50, 50, 50, 50, 50, 50, 50, 10, 10, 20, 30, 30, 20, 10, 10, 5, 5, 10, 25, 25, 10, 5, 5,
           0, 0, 0, 20, 20, 0, 0, 0, 5, -5, -10, 0, 0, -10, -5, 5, 5, 10, 10, -20, -20, 10, 10, 5, 0, 0, 0, 0, 0, 0, 0, 0],
    KNIGHT: [-50, -40, -30, -30, -30, -30, -40, -50, -40, -20, 0, 0, 0, 0, -20, -40, -30, 0, 10, 15, 15, 10, 0, -30, -30, 5, 15, 20, 20, 15, 5, -30,
             -30, 0, 15, 20, 20, 15, 0, -30, -30, 5, 10, 15, 15, 10, 5, -30, -40, -20, 0, 5, 5, 0, -20, -40, -50, -40, -30, -30, -30, -30, -40, -50],
    BISHOP: [-20, -10, -10, -10, -10, -10, -10, -20, -10, 0, 0, 0, 0, 0, 0, -10, -10, 0, 5, 10, 10, 5, 0, -10, -10, 5, 5, 10, 10, 5, 5, -10,
             -10, 0, 10, 10, 10, 10, 0, -10, -10, 10, 10, 10, 10, 10, 10, -10, -10, 5, 0, 0, 0, 0, 5, -10, -20, -10, -10, -10, -10, -10, -10, -20],
    ROOK: [0, 0, 0, 0, 0, 0, 0, 0, 5, 10, 10, 10, 10, 10, 10, 5, -5, 0, 0, 0, 0, 0, 0, -5, -5, 0, 0, 0, 0, 0, 0, -5,
           -5, 0, 0, 0, 0, 0, 0, -5, -5, 0, 0, 0, 0, 0, 0, -5, -5, 0, 0, 0, 0, 0, 0, -5, 0, 0, 0, 5, 5, 0, 0, 0],
    QUEEN: [-20, -10, -10, -5, -5, -10, -10, -20, -10, 0, 0, 0, 0, 0, 0, -10, -10, 0, 5, 5, 5, 5, 0, -10, -5, 0, 5, 5, 5, 5, 0, -5,
            0, 0, 5, 5, 5, 5, 0, -5, -10, 5, 5, 5, 5, 5, 0, -10, -10, 0, 5, 0, 0, 0, 0, -10, -20, -10, -10, -5, -5, -10, -10, -20],
    KING: [-30, -40, -40, -50, -50, -40, -40, -30, -30, -40, -40, -50, -50, -40, -40, -30, -30, -40, -40, -50, -50, -40, -40, -30, -30, -40, -40, -50, -50, -40, -40, -30,
           -20, -30, -30, -40, -40, -30, -30, -20, -10, -20, -20, -20, -20, -20, -20, -10, 20, 20, 0, 0, 0, 0, 20, 20, 20, 30, 10, 0, 0, 10, 30, 20],
}
_KING_END = [-50, -40, -30, -20, -20, -30, -40, -50, -30, -20, -10, 0, 0, -10, -20, -30, -30, -10, 20, 30, 30, 20, -10, -30, -30, -10, 30, 40, 40, 30, -10, -30,
             -30, -10, 30, 40, 40, 30, -10, -30, -30, -10, 20, 30, 30, 20, -10, -30, -30, -30, 0, 0, 0, 0, -30, -30, -50, -30, -30, -30, -30, -30, -30, -50]
# tables laid out like a board seen from White's side (rank 8 first); index them from each side's point of view
PST_W = {t: [PIECE_VALUE[t] + _PST[t][(7 - (s >> 3)) * 8 + (s & 7)] for s in range(64)] for t in _PST}
PST_B = {t: [PIECE_VALUE[t] + _PST[t][(s >> 3) * 8 + (s & 7)] for s in range(64)] for t in _PST}
KEND_W = [_KING_END[(7 - (s >> 3)) * 8 + (s & 7)] for s in range(64)]
KEND_B = [_KING_END[(s >> 3) * 8 + (s & 7)] for s in range(64)]

OPENING_BOOK = [
    "e4 e5 Nf3 Nc6 Bb5 a6 Ba4 Nf6 O-O Be7", "e4 e5 Nf3 Nc6 Bc4 Bc5 c3 Nf6 d3 d6", "e4 c5 Nf3 d6 d4 cxd4 Nxd4 Nf6 Nc3 a6",
    "e4 e6 d4 d5 Nc3 Nf6 Bg5 Be7 e5 Nfd7", "e4 c6 d4 d5 Nc3 dxe4 Nxe4 Bf5 Ng3 Bg6", "d4 d5 c4 e6 Nc3 Nf6 Bg5 Be7 e3 O-O",
    "d4 Nf6 c4 g6 Nc3 Bg7 e4 d6 Nf3 O-O", "d4 d5 c4 c6 Nf3 Nf6 Nc3 dxc4 a4 Bf5", "c4 e5 Nc3 Nf6 Nf3 Nc6 g3 d5 cxd5 Nxd5",
    "Nf3 d5 g3 Nf6 Bg2 e6 O-O Be7 d3 O-O", "d4 d5 Nf3 Nf6 Bf4 e6 e3 c5 c3 Nc6", "e4 e5 Nf3 Nf6 Nxe5 d6 Nf3 Nxe4 d4 d5",
]
LEVELS = {
    "easy": {"depth": 2, "seconds": 0.6, "margin": 150, "book": 0},
    "medium": {"depth": 3, "seconds": 1.5, "margin": 10, "book": 6},
    "hard": {"depth": 6, "seconds": 1.5, "margin": 0, "book": 10},     # (website: thinks for less time, so the page doesn't freeze long)
}


class SearchStop(Exception):
    pass


class Searcher:
    """Alpha-beta search: looks a few moves ahead, assuming both sides play their best, and scores the positions it reaches."""

    def __init__(self, board, deadline=None, stop=None):
        self.b = board.copy()
        self.deadline = deadline
        self.stop = stop
        self.nodes = 0

    def evaluate(self):
        """The position's score for the side to move, in hundredths of a pawn."""
        b = self.b.b
        total, queens, minor_major = 0, 0, 0
        wk = bk = 0
        wb = bb = 0
        for s in range(64):
            p = b[s]
            if p == 0:
                continue
            if p > 0:
                if p == KING:
                    wk = s
                else:
                    total += PST_W[p][s]
                    if p == QUEEN:
                        queens += 1
                    elif p != PAWN:
                        minor_major += 1
                    if p == BISHOP:
                        wb += 1
            else:
                if p == -KING:
                    bk = s
                else:
                    total -= PST_B[-p][s]
                    if p == -QUEEN:
                        queens += 1
                    elif p != -PAWN:
                        minor_major += 1
                    if p == -BISHOP:
                        bb += 1
        endgame = queens == 0 or minor_major <= 3
        total += (KEND_W[wk] - KEND_B[bk]) if endgame else (PST_W[KING][wk] - PST_B[KING][bk])
        if wb >= 2:
            total += 30                                                    # the bishop pair
        if bb >= 2:
            total -= 30
        return total if self.b.turn == WHITE else -total

    def _tick(self):
        self.nodes += 1
        if self.nodes & 255 == 0:
            if (self.deadline is not None and time.time() > self.deadline) or (self.stop is not None and self.stop.is_set()):
                raise SearchStop()

    def _order(self, moves, first=None):
        b = self.b.b
        def score(m):
            if m == first:
                return 10 ** 6
            frm, to, promo = m
            s = 0
            victim = b[to]
            if victim:
                s += 10 * PIECE_VALUE[abs(victim)] - PIECE_VALUE[abs(b[frm])] // 10 + 1000
            elif abs(b[frm]) == PAWN and (frm & 7) != (to & 7):
                s += 1000 + 900
            if promo:
                s += PIECE_VALUE[promo] + 800
            return s
        moves.sort(key=score, reverse=True)
        return moves

    def quiesce(self, alpha, beta, ply):
        """Keep looking at captures until things are quiet, so we never score a position in the middle of an exchange."""
        self._tick()
        stand = self.evaluate()
        if stand >= beta:
            return stand
        if stand > alpha:
            alpha = stand
        board = self.b
        color = board.turn
        ki = 0 if color == WHITE else 1
        for m in self._order(board.pseudo_moves(captures_only=True)):
            u = board.make(m)
            if board.attacked(board.kpos[ki], -color):
                board.unmake(m, u)
                continue
            score = -self.quiesce(-beta, -alpha, ply + 1)
            board.unmake(m, u)
            if score >= beta:
                return score
            if score > alpha:
                alpha = score
        return alpha

    def negamax(self, depth, alpha, beta, ply):
        self._tick()
        board = self.b
        color = board.turn
        ki = 0 if color == WHITE else 1
        if depth <= 0:
            return self.quiesce(alpha, beta, ply)
        in_check = board.attacked(board.kpos[ki], -color)
        if in_check:
            depth += 1                                                     # look deeper when in check
        best, legal = -INF, 0
        for m in self._order(board.pseudo_moves()):
            u = board.make(m)
            if board.attacked(board.kpos[ki], -color):
                board.unmake(m, u)
                continue
            legal += 1
            score = -self.negamax(depth - 1, -beta, -alpha, ply + 1)
            board.unmake(m, u)
            if score > best:
                best = score
                if score > alpha:
                    alpha = score
                    if alpha >= beta:
                        break
        if legal == 0:
            return -MATE + ply if in_check else 0                          # checkmate (sooner is worse for the mated side) / stalemate
        return best

    def root(self, depth, moves, margin=0, first=None):
        """Score the moves at the root. Returns [(score, move)] for every move within `margin` of the best (best first)."""
        board = self.b
        results, best = [], -INF
        for m in self._order(list(moves), first):
            u = board.make(m)
            alpha = best - margin - 1 if best > -INF else -INF
            score = -self.negamax(depth - 1, -INF, -alpha, 1)
            board.unmake(m, u)
            if score > alpha:
                results.append((score, m))
                if score > best:
                    best = score
        results = [(s, m) for s, m in results if s >= best - margin]
        results.sort(key=lambda x: -x[0])
        return results


def book_move(game):
    """A move from the opening book if the game so far matches a line in it (None otherwise)."""
    if game.start_fen != START_FEN:
        return None
    played = [san for move, san, cap, piece in game.moves]
    options = []
    for line in OPENING_BOOK:
        words = line.split()
        if len(played) < len(words) and [w for w in words[:len(played)]] == [s.replace("+", "").replace("#", "") for s in played]:
            options.append(words[len(played)])
    for text in random.sample(options, len(options)):
        m = game.board.parse_san(text)
        if m is not None:
            return m
    return None


def choose_move(game, level="medium", stop=None, rng=None):
    """The computer's move for the current position. level is 'easy', 'medium' or 'hard'."""
    rng = rng or random
    cfg = LEVELS[level]
    legal = game.board.legal_moves()
    if not legal:
        return None
    if len(legal) == 1:
        return legal[0]
    if len(game.moves) < cfg["book"]:
        m = book_move(game)
        if m is not None:
            return m
    deadline = time.time() + cfg["seconds"]
    searcher = Searcher(game.board, deadline, stop)
    best = None
    try:
        first = None
        for depth in range(1, cfg["depth"] + 1):
            results = searcher.root(depth, legal, cfg["margin"] if depth == cfg["depth"] else 0, first)
            if results:
                best = results
                first = results[0][1]
            if results and abs(results[0][0]) > MATE - 100:
                break                                                      # found a forced mate: no need to look further
    except SearchStop:
        pass
    if not best:
        return rng.choice(legal)
    if cfg["margin"] and len(best) > 1:
        weights = [1.0 / (1 + (best[0][0] - s) / 40.0) for s, m in best]   # better moves are more likely, but not always chosen
        return rng.choices([m for s, m in best], weights)[0]
    return best[0][1]


# ===========================================================================
# PUZZLES: "White to move and checkmate in 2". The computer checks every answer, so any move that still forces mate counts.
# ===========================================================================
def is_mate(board):
    return board.in_check() and not board.legal_moves()


def mate_in(board, n):
    """Can the side to move force checkmate within n of its own moves? (n = 1 or 2 is quick.)"""
    for m in board.legal_moves():
        undo = board.make(m)
        try:
            if forced_after(board, n):
                return True
        finally:
            board.unmake(m, undo)
    return False


def forced_after(board, n):
    """We just moved, with n of our moves used up including that one: is the other side lost for sure?"""
    if is_mate(board):
        return True
    if n <= 1:
        return False
    replies = board.legal_moves()
    if not replies:                                   # (stalemate is NOT a win)
        return False
    for r in replies:
        undo = board.make(r)
        try:
            ok = mate_in(board, n - 1)
        finally:
            board.unmake(r, undo)
        if not ok:
            return False
    return True


PUZZLES = [   # (position, mate in how many moves, a little hint). The first moves are easy; they get harder.
    ("6k1/5ppp/8/8/8/8/5PPP/3R2K1 w - - 0 1", 1, "The king is stuck behind its own pawns..."),
    ("r1bqkb1r/pppp1ppp/2n2n2/4p2Q/2B1P3/8/PPPP1PPP/RNB1K1NR w KQkq - 4 4", 1, "Two pieces aim at the same square."),
    ("7k/7p/5N2/8/8/8/8/6RK w - - 0 1", 1, "The knight guards the escape squares."),
    ("7k/5Q2/6K1/8/8/8/8/8 w - - 0 1", 1, "Queen and king together."),
    ("7k/8/8/8/8/8/R7/1R4K1 w - - 0 1", 2, "Use one rook to make a wall."),
    ("r6k/6pp/7N/8/8/1Q6/8/6K1 w - - 0 1", 2, "Give something away first - the knight finishes it."),
    ("r1b2k1r/ppp1bppp/8/1B1Q4/5q2/2P5/PPP2PPP/R3R1K1 w - - 1 0", 2, "A queen sacrifice opens the e-file."),
    ("kbK5/pp6/1P6/8/8/8/8/R7 w - - 0 1", 2, "Make the pawn take your rook."),
]


# ===========================================================================
# THE INTERFACE: drawing the board and pieces, mouse / keyboard, menu, sounds
# ===========================================================================
THEMES = {"CLASSIC": ((240, 217, 181), (181, 136, 99)), "GREEN": ((238, 238, 210), (118, 150, 86)),
          "BLUE": ((222, 227, 230), (122, 146, 164)), "MIDNIGHT": ((168, 172, 190), (84, 90, 124))}
THEME_ORDER = list(THEMES)
BG = (30, 32, 40)
PANEL = (42, 45, 56)
TEXT = (232, 232, 238)
DIM = (150, 154, 168)
GOLD = (255, 214, 110)
WHITE_FILL, WHITE_LINE = (250, 246, 236), (52, 44, 38)
BLACK_FILL, BLACK_LINE = (66, 62, 70), (12, 10, 12)
SS = 4                                          # pieces are drawn this many times bigger, then shrunk, so their edges are smooth
LEVEL_ORDER = ["easy", "medium", "hard"]
CLOCK_ORDER = ["off", "3 min", "5 min", "10 min"]       # CHESS CLOCK: minutes for each player
PIECE_STYLES = ["classic", "robot"]


def smooth_scale(surface, size):
    fn = getattr(pygame.transform, "smoothscale", None) or pygame.transform.scale
    return fn(surface, size)


_FONTS = {}


def make_font(size, bold=False):
    """A font of this size (kept, so it isn't looked up again every frame)."""
    if (size, bold) not in _FONTS:
        try:
            _FONTS[(size, bold)] = pygame.font.SysFont("segoeui,helveticaneue,arial,dejavusans", size, bold=bold)
        except Exception:
            _FONTS[(size, bold)] = pygame.font.Font(None, size)
    return _FONTS[(size, bold)]


def robot_piece_surface(ptype, color, size):
    """ROBOT pieces: little metal robots (silver with blue eyes for White, gunmetal with red eyes for Black)."""
    metal, dark, eye = ((214, 220, 232), (70, 78, 96), (80, 200, 255)) if color == WHITE else ((70, 74, 86), (16, 16, 22), (255, 70, 60))
    big = size * SS
    sf = pygame.Surface((big, big), pygame.SRCALPHA)
    k = big / 100.0
    lw = max(2, int(2.6 * k))

    def box(x, y, w, h, f=metal, r=6):
        rect = pygame.Rect(int(x * k), int(y * k), int(w * k), int(h * k))
        pygame.draw.rect(sf, f, rect, border_radius=int(r * k))
        pygame.draw.rect(sf, dark, rect, lw, border_radius=int(r * k))

    def eyes(y, gap=8, r=3.2):
        for ex in (50 - gap, 50 + gap):
            pygame.draw.circle(sf, eye, (int(ex * k), int(y * k)), int(r * k))

    box(22, 80, 56, 11, r=3)                                   # tracks
    for tx in (30, 42, 54, 66):
        pygame.draw.circle(sf, dark, (int(tx * k), int(85.5 * k)), int(3 * k))
    if ptype == PAWN:
        box(36, 52, 28, 28)
        box(38, 30, 24, 22)
        eyes(41, 6, 2.6)
        pygame.draw.line(sf, dark, (int(50 * k), int(30 * k)), (int(50 * k), int(20 * k)), lw)
        pygame.draw.circle(sf, eye, (int(50 * k), int(19 * k)), int(3.5 * k))
    elif ptype == ROOK:
        box(30, 36, 40, 44)
        box(26, 16, 48, 22)
        for bx in (26, 42, 58):
            box(bx, 8, 12, 10, r=2)
        pygame.draw.rect(sf, eye, (int(34 * k), int(23 * k), int(32 * k), int(7 * k)), border_radius=int(3 * k))    # visor
    elif ptype == BISHOP:
        box(34, 50, 32, 30)
        pygame.draw.polygon(sf, metal, [(int(50 * k), int(6 * k)), (int(70 * k), int(50 * k)), (int(30 * k), int(50 * k))])
        pygame.draw.polygon(sf, dark, [(int(50 * k), int(6 * k)), (int(70 * k), int(50 * k)), (int(30 * k), int(50 * k))], lw)
        eyes(36, 6, 3)
    elif ptype == KNIGHT:
        box(34, 54, 32, 26)
        pygame.draw.polygon(sf, metal, [(int(x * k), int(y * k)) for x, y in ((36, 56), (30, 30), (44, 12), (70, 22), (74, 40), (56, 44), (62, 56))])
        pygame.draw.polygon(sf, dark, [(int(x * k), int(y * k)) for x, y in ((36, 56), (30, 30), (44, 12), (70, 22), (74, 40), (56, 44), (62, 56))], lw)
        pygame.draw.circle(sf, eye, (int(56 * k), int(27 * k)), int(4 * k))
        pygame.draw.line(sf, dark, (int(44 * k), int(12 * k)), (int(40 * k), int(4 * k)), lw)       # ear antenna
    elif ptype == QUEEN:
        box(32, 48, 36, 32)
        box(30, 22, 40, 26)
        eyes(34, 9, 3.4)
        for cx in (32, 50, 68):                                  # crown spikes
            pygame.draw.polygon(sf, eye, [(int((cx - 5) * k), int(22 * k)), (int((cx + 5) * k), int(22 * k)), (int(cx * k), int(8 * k))])
    elif ptype == KING:
        box(30, 46, 40, 34)
        box(28, 22, 44, 26)
        eyes(34, 9, 3.4)
        pygame.draw.rect(sf, eye, (int(47 * k), int(3 * k), int(6 * k), int(19 * k)))                 # a glowing cross on top
        pygame.draw.rect(sf, eye, (int(41 * k), int(8 * k), int(18 * k), int(6 * k)))
    return smooth_scale(sf, (size, size))


def piece_surface(ptype, color, size, style="classic"):
    """One chess piece drawn with shapes (no image files needed). color is WHITE or BLACK."""
    if style == "robot":
        return robot_piece_surface(ptype, color, size)
    fill, line = (WHITE_FILL, WHITE_LINE) if color == WHITE else (BLACK_FILL, BLACK_LINE)
    big = size * SS
    sf = pygame.Surface((big, big), pygame.SRCALPHA)
    k = big / 100.0
    lw = max(2, int(2.6 * k))

    def pts(points):
        return [(x * k, y * k) for x, y in points]

    def poly(points, f=fill):
        pygame.draw.polygon(sf, f, pts(points))
        pygame.draw.polygon(sf, line, pts(points), lw)

    def circle(cx, cy, r, f=fill):
        pygame.draw.circle(sf, f, (int(cx * k), int(cy * k)), int(r * k))
        pygame.draw.circle(sf, line, (int(cx * k), int(cy * k)), int(r * k), lw)

    def ellipse(cx, cy, rx, ry, f=fill):
        rect = pygame.Rect(int((cx - rx) * k), int((cy - ry) * k), int(2 * rx * k), int(2 * ry * k))
        pygame.draw.ellipse(sf, f, rect)
        pygame.draw.ellipse(sf, line, rect, lw)

    def base():
        poly([(20, 90), (80, 90), (78, 80), (22, 80)])
        poly([(27, 80), (73, 80), (70, 72), (30, 72)])

    if ptype == PAWN:
        base()
        poly([(39, 46), (61, 46), (68, 73), (32, 73)])
        ellipse(50, 45, 15, 4)
        circle(50, 31, 12)
    elif ptype == ROOK:
        base()
        poly([(33, 38), (67, 38), (71, 73), (29, 73)])
        poly([(26, 17), (36, 17), (36, 24), (43, 24), (43, 17), (57, 17), (57, 24), (64, 24), (64, 17), (74, 17), (74, 36), (26, 36)])
    elif ptype == BISHOP:
        base()
        poly([(39, 54), (61, 54), (69, 73), (31, 73)])
        ellipse(50, 50, 16, 4)
        ellipse(50, 33, 12, 17)
        circle(50, 13, 4.5)
        pygame.draw.line(sf, line, (int(46 * k), int(31 * k)), (int(57 * k), int(23 * k)), lw + 1)
    elif ptype == KNIGHT:
        base()
        poly([(29, 73), (31, 60), (38, 52), (33, 47), (24, 45), (20, 39), (24, 33), (35, 24), (40, 12), (47, 19), (53, 13), (57, 24), (68, 34), (74, 52), (72, 73)])
        circle(40, 30, 2.6, line)
        circle(24, 38, 1.6, line)
        pygame.draw.line(sf, line, (int(57 * k), int(27 * k)), (int(52 * k), int(50 * k)), lw)
    elif ptype == QUEEN:
        base()
        poly([(36, 73), (64, 73), (62, 52), (38, 52)])
        poly([(29, 52), (22, 26), (37, 41), (41, 20), (50, 38), (59, 20), (63, 41), (78, 26), (71, 52)])
        for cx, cy in ((22, 24), (41, 17), (59, 17), (78, 24), (50, 12)):
            circle(cx, cy, 4)
    elif ptype == KING:
        base()
        poly([(35, 73), (65, 73), (63, 50), (37, 50)])
        poly([(31, 50), (29, 38), (40, 30), (60, 30), (71, 38), (69, 50)])
        poly([(46, 6), (54, 6), (54, 13), (62, 13), (62, 21), (54, 21), (54, 31), (46, 31), (46, 21), (38, 21), (38, 13), (46, 13)])
    return smooth_scale(sf, (size, size))


def make_sounds():
    """Little synthesized clicks (move / capture / check / game over). If there is no sound device the game is just silent."""
    try:
        import array
        pygame.mixer.init(22050, -16, 1)
        rate = 22050
        rnd = random.Random(7)

        def build(parts):
            n = max(int(rate * (off + dur)) for off, dur, f, vol, noise in parts)
            data = [0.0] * n
            for off, dur, freq, vol, noise in parts:
                for i in range(int(rate * dur)):
                    t = i / rate
                    env = (1 - i / (rate * dur)) ** 2
                    v = (math.sin(2 * math.pi * freq * t) if freq else 0.0) * (1 - noise) + (rnd.uniform(-1, 1) if noise else 0.0) * noise
                    data[int(off * rate) + i] += v * env * vol
            peak = max(max(data), -min(data)) or 1.0
            buf = array.array("h", [int(v / peak * 22000) for v in data])
            return pygame.mixer.Sound(buffer=buf.tobytes())
        return {"move": build([(0, 0.07, 170, 0.8, 0.45)]), "capture": build([(0, 0.11, 130, 0.9, 0.6), (0, 0.05, 330, 0.4, 0.2)]),
                "check": build([(0, 0.09, 660, 0.7, 0.0), (0.08, 0.14, 880, 0.7, 0.0)]),
                "end": build([(0, 0.5, 392, 0.6, 0.0), (0, 0.5, 494, 0.5, 0.0), (0, 0.5, 587, 0.5, 0.0)]), "illegal": build([(0, 0.08, 110, 0.7, 0.3)])}
    except Exception:
        return {}


class Button:
    def __init__(self, rect, label, action, color=(70, 76, 98)):
        self.rect, self.label, self.action, self.color = pygame.Rect(rect), label, action, color


class ChessApp:
    """Everything on screen. The window loop (main) just feeds it events, calls update() and draw()."""
    W, H = 980, 690
    SQ = 76
    BX, BY = 44, 40

    def __init__(self, sync_ai=False, save_dir=None, sounds=True):
        self.sync_ai = sync_ai                       # (tests: let the computer think right away instead of in a background thread)
        self.save_dir = save_dir or os.path.dirname(os.path.abspath(__file__))
        self.running = True
        self.state = "menu"
        self.settings = {"mode": "computer", "side": "white", "level": "medium", "theme": "CLASSIC", "clock": "off", "pieces": "classic"}
        self.clock = None                            # CHESS CLOCK: {WHITE: seconds left, BLACK: seconds left} (None = no clock)
        self.clock_tick = 0
        self.puzzle_index = 0                        # PUZZLES: which one you're on, and how many you've solved
        self.puzzles_solved = set()
        self.sound_on = sounds
        self.sounds = make_sounds() if sounds else {}
        self.f_big, self.f_med, self.f_small, self.f_tiny = make_font(40, True), make_font(24, True), make_font(18), make_font(14)
        self.f_coord = make_font(13, True)
        self.cache = {}
        self.game = ChessGame()
        self.humans = {WHITE: True, BLACK: False}
        self.flipped = False
        self.selected, self.targets = None, []
        self.drag = None
        self.anim = None
        self.promo = None
        self.view_ply = None                         # None = the live position, otherwise the move number being reviewed
        self.over_dialog = False
        self.ai_gen, self.ai_thinking, self.ai_start, self.ai_result, self.ai_stop = 0, False, 0, None, threading.Event()
        self.hint = None
        self.hint_until = 0
        self.ai_hint = False
        self.message, self.message_until = "", 0
        self.list_scroll = 0
        self.menu_buttons, self.buttons = [], []
        self.build_menu()
        self.build_buttons()

    # ------------------------------------------------------------------ layout
    @property
    def board_px(self):
        return self.SQ * 8

    def square_xy(self, s):
        f, r = s & 7, s >> 3
        col, row = (7 - f, r) if self.flipped else (f, 7 - r)
        return self.BX + col * self.SQ, self.BY + row * self.SQ

    def square_at(self, pos):
        x, y = pos[0] - self.BX, pos[1] - self.BY
        if not (0 <= x < self.board_px and 0 <= y < self.board_px):
            return None
        col, row = x // self.SQ, y // self.SQ
        f, r = (7 - col, row) if self.flipped else (col, 7 - row)
        return r * 8 + f

    def now(self):
        return pygame.time.get_ticks()

    def say(self, text, ms=2200):
        self.message, self.message_until = text, self.now() + ms

    def play(self, name):
        if self.sound_on and name in self.sounds:
            try:
                self.sounds[name].play()
            except Exception:
                pass

    # ------------------------------------------------------------------ buttons
    def build_menu(self):
        s = self.settings
        cx = self.W // 2
        self.menu_buttons = []

        def group(y, key, options, labels=None):
            w, gap = 150, 12
            x0 = cx - (len(options) * w + (len(options) - 1) * gap) // 2
            for i, opt in enumerate(options):
                self.menu_buttons.append((Button((x0 + i * (w + gap), y, w, 36), (labels or options)[i].upper(), ("set", key, opt)), key, opt))
        step = 62
        group(158, "mode", ["players", "computer", "puzzles"], ["2 players", "vs computer", "puzzles"])
        y = 158 + step
        if s["mode"] == "computer":
            group(y, "side", ["white", "black", "random"])
            group(y + step, "level", LEVEL_ORDER)
            y += 2 * step
        if s["mode"] != "puzzles":
            group(y, "clock", CLOCK_ORDER)
            y += step
        group(y, "theme", THEME_ORDER)
        group(y + step, "pieces", PIECE_STYLES)
        y += 2 * step - 6
        self.menu_buttons.append((Button((cx - 130, y, 260, 50), "START GAME", ("start",), (60, 150, 90)), None, None))
        self.menu_buttons.append((Button((cx - 130, y + 58, 260, 36), "QUIT", ("quit",), (140, 70, 70)), None, None))

    def build_buttons(self):
        px = self.BX + self.board_px + 28
        w, h, gap = 130, 38, 8
        self.buttons = []
        spec = [("NEW GAME", ("new",)), ("UNDO", ("undo",)), ("FLIP BOARD", ("flip",)), ("HINT", ("hint",)), ("RESIGN", ("resign",)), ("SAVE PGN", ("save",)),
                ("THEME", ("theme",)), ("SOUND", ("sound",))]
        for i, (label, action) in enumerate(spec):
            self.buttons.append(Button((px + (i % 2) * (w + gap), 466 + (i // 2) * (h + gap), w, h), label, action))
        self.buttons.append(Button((px, 466 + 4 * (h + gap), 2 * w + gap, h), "MENU", ("menu",), (96, 70, 70)))

    def do_action(self, action):
        kind = action[0]
        if kind == "set":
            self.settings[action[1]] = action[2]
            self.build_menu()
        elif kind == "start":
            self.new_game()
        elif kind == "quit":
            self.say("This is the website version - just close the page to stop")
        elif kind == "new":
            self.new_game()
        elif kind == "undo":
            self.undo()
        elif kind == "flip":
            self.flipped = not self.flipped
        elif kind == "hint":
            self.request_hint()
        elif kind == "resign":
            self.resign()
        elif kind == "save":
            self.save_pgn()
        elif kind == "theme":
            self.cycle_theme()
        elif kind == "sound":
            self.sound_on = not self.sound_on
            self.say("Sound " + ("on" if self.sound_on else "off"))
        elif kind == "menu":
            self.cancel_ai()
            self.state = "menu"

    # ------------------------------------------------------------------ game control
    def new_game(self):
        self.cancel_ai()
        s = self.settings
        if s["mode"] == "puzzles":
            self.start_puzzle(self.puzzle_index + (1 if getattr(self, "puzzle_done", False) else 0))     # (solved: on to the next one)
            return
        self.game = ChessGame()
        mins = {"3 min": 3, "5 min": 5, "10 min": 10}.get(s["clock"])
        self.clock = {WHITE: mins * 60.0, BLACK: mins * 60.0} if mins else None
        self.clock_tick = self.now()
        side = random.choice(["white", "black"]) if s["side"] == "random" else s["side"]
        if s["mode"] == "players":
            self.humans = {WHITE: True, BLACK: True}
            self.flipped = False
        else:
            self.humans = {WHITE: side == "white", BLACK: side == "black"}
            self.flipped = side == "black"
        self.state, self.selected, self.targets, self.drag, self.anim, self.promo = "game", None, [], None, None, None
        self.view_ply, self.over_dialog, self.hint, self.list_scroll = None, False, None, 0
        self.say("New game - White moves first" if s["mode"] == "players" else "You play " + ("White" if self.humans[WHITE] else "Black"))
        self.after_move(first=True)

    def cycle_pieces(self):
        i = PIECE_STYLES.index(self.settings["pieces"])
        self.settings["pieces"] = PIECE_STYLES[(i + 1) % len(PIECE_STYLES)]
        self.build_menu()

    def start_puzzle(self, i):
        """Set up puzzle number i (you play the side to move; the computer defends)."""
        self.cancel_ai()
        self.puzzle_index = i % len(PUZZLES)
        fen, n, hint = PUZZLES[self.puzzle_index]
        self.game = ChessGame(fen)
        me = self.game.turn
        self.humans = {WHITE: me == WHITE, BLACK: me == BLACK}
        self.flipped = me == BLACK
        self.clock = None
        self.puzzle_moves_left = n
        self.puzzle_done = False
        self.state, self.selected, self.targets, self.drag, self.anim, self.promo = "game", None, [], None, None, None
        self.view_ply, self.over_dialog, self.hint, self.list_scroll = None, False, None, 0
        self.say(f"PUZZLE {self.puzzle_index + 1}: {'White' if me == WHITE else 'Black'} to move - checkmate in {n}!", 4000)

    def puzzle_check(self):
        """You just moved in a puzzle: right (keep going / solved) or wrong (it's taken back)?"""
        board = self.game.board
        n = self.puzzle_moves_left
        if is_mate(board):
            self.puzzles_solved.add(self.puzzle_index)
            self.puzzle_done = True
            self.say("SOLVED!  Press N for the next puzzle.", 6000)
            return True
        if forced_after(board, n):
            self.puzzle_moves_left = n - 1
            self.say("Good move!  Keep going...", 2500)
            return True
        self.game.pop()                                     # not the answer: take it back
        self.play("illegal")
        self.say("Not quite - that doesn't force checkmate. Try again!  (H shows a hint)", 3500)
        self.anim = None
        return False

    def cycle_theme(self):
        i = THEME_ORDER.index(self.settings["theme"])
        self.settings["theme"] = THEME_ORDER[(i + 1) % len(THEME_ORDER)]
        self.cache = {k: v for k, v in self.cache.items() if k[0] == "piece"}
        self.build_menu()

    def live(self):
        return self.view_ply is None or self.view_ply >= len(self.game.moves)

    def can_move(self):
        return (self.state == "game" and self.live() and self.game.status() is None and self.humans[self.game.turn] and not self.ai_thinking
                and self.promo is None and self.anim is None)

    def do_move(self, move, from_ai=False):
        game = self.game
        board = game.board
        frm, to, promo = move
        piece = board.b[frm]
        captured = board.b[to] != 0 or (abs(piece) == PAWN and (frm & 7) != (to & 7))
        items = [(piece, frm, to)]
        if abs(piece) == KING and abs((to & 7) - (frm & 7)) == 2:
            items.append((board.b[frm + 3] if to > frm else board.b[frm - 4], frm + 3 if to > frm else frm - 4, frm + 1 if to > frm else frm - 1))
        game.push(move)
        self.anim = {"items": items, "start": self.now(), "dur": 170, "dest": {to} | ({items[1][2]} if len(items) > 1 else set())}
        self.selected, self.targets, self.drag, self.hint, self.view_ply = None, [], None, None, None
        st = game.status()
        self.play("check" if board.in_check() and not st else "capture" if captured else "move")
        self.after_move()

    def after_move(self, first=False):
        if self.settings["mode"] == "puzzles" and not first and self.state == "game" and self.game.moves and self.humans[-self.game.turn]:
            if not self.puzzle_check():
                return
        st = self.game.status()
        if st is not None:
            self.over_dialog = True
            self.play("end")
            return
        if self.state == "game" and not self.humans[self.game.turn]:
            self.start_ai()

    def undo(self):
        if self.state != "game" or not self.game.moves:
            return
        if self.settings["mode"] == "puzzles":               # (in a puzzle, undo starts it again)
            self.start_puzzle(self.puzzle_index)
            return
        self.cancel_ai()
        self.game.pop()
        if self.settings["mode"] == "computer" and self.game.moves and not self.humans[self.game.turn]:
            self.game.pop()                                       # also take back the computer's reply, so it's your move again
        self.selected, self.targets, self.drag, self.anim, self.promo, self.hint, self.view_ply, self.over_dialog = None, [], None, None, None, None, None, False
        self.after_move()

    def resign(self):
        if self.state != "game" or self.game.status() is not None:
            return
        who = self.game.turn if self.settings["mode"] == "players" else (WHITE if self.humans[WHITE] else BLACK)
        self.cancel_ai()
        self.game.finish("resign", -who)
        self.over_dialog = True
        self.play("end")

    def save_pgn(self):
        names = {WHITE: "Player" if self.humans[WHITE] else "Computer (" + self.settings["level"] + ")", BLACK: "Player" if self.humans[BLACK] else "Computer (" + self.settings["level"] + ")"}
        if self.settings["mode"] == "players":
            names = {WHITE: "White", BLACK: "Black"}
        path = os.path.join(self.save_dir, "chess_game_" + time.strftime("%Y%m%d_%H%M%S") + ".pgn")
        try:
            with open(path, "w") as f:
                f.write(self.game.pgn(names[WHITE], names[BLACK]))
            self.say("Saved " + os.path.basename(path), 3500)
            return path
        except Exception as e:
            self.say("Couldn't save the game here", 3500)
            return None

    # ------------------------------------------------------------------ the computer player
    def cancel_ai(self):
        self.ai_gen += 1
        self.ai_stop.set()
        self.ai_thinking, self.ai_result = False, None

    def start_ai(self, hint=False):
        self.ai_gen += 1
        gen = self.ai_gen
        self.ai_stop = threading.Event()
        stop = self.ai_stop
        snapshot = self.game.clone()
        level = "medium" if hint else self.settings["level"]
        self.ai_thinking, self.ai_start, self.ai_result = True, self.now(), None
        self.ai_hint = hint

        def work():
            move = choose_move(snapshot, level, stop)
            if not stop.is_set():
                self.ai_result = (gen, move)
        if self.sync_ai:
            work()
        else:
            threading.Thread(target=work, daemon=True).start()

    def request_hint(self):
        if not self.can_move():
            self.say("Hints are for your turn")
            return
        if self.settings["mode"] == "puzzles":
            self.say("HINT: " + PUZZLES[self.puzzle_index][2], 4500)
            return
        self.start_ai(hint=True)
        self.say("Thinking of a hint...", 1500)

    def update(self):
        if self.anim and self.now() - self.anim["start"] > self.anim["dur"]:
            self.anim = None
        now = self.now()
        if self.clock is not None and self.state == "game" and self.game.status() is None and self.live() and self.game.moves:
            side = self.game.turn                              # (the clock starts once White has moved)
            self.clock[side] = max(0.0, self.clock[side] - (now - self.clock_tick) / 1000.0)
            if self.clock[side] <= 0:
                self.cancel_ai()
                self.game.finish("time", -side)                # out of time: the other player wins
                self.over_dialog = True
                self.play("end")
        self.clock_tick = now
        if self.ai_result is not None and self.ai_result[0] == self.ai_gen:
            wait = 0 if self.ai_hint or self.sync_ai else 380 - (self.now() - self.ai_start)        # (a small pause so replies don't feel instant)
            if wait <= 0:
                move = self.ai_result[1]
                self.ai_result, self.ai_thinking = None, False
                if self.ai_hint:
                    self.hint, self.hint_until = move, self.now() + 4000
                elif move is not None and self.state == "game" and self.anim is None:
                    self.do_move(move, from_ai=True)

    # ------------------------------------------------------------------ events
    def handle(self, e):
        if e.type == pygame.QUIT:
            self.running = False
        elif e.type == pygame.KEYDOWN:
            self.on_key(e)
        elif e.type == pygame.MOUSEBUTTONDOWN:
            if e.button == 1:
                self.on_press(e.pos)
            elif e.button == 3:
                self.selected, self.targets, self.drag = None, [], None
            elif e.button in (4, 5) and self.state == "game":
                self.list_scroll = max(0, self.list_scroll + (-1 if e.button == 4 else 1))
        elif e.type == pygame.MOUSEBUTTONUP and e.button == 1:
            self.on_release(e.pos)
        elif e.type == pygame.MOUSEMOTION and self.drag:
            self.drag["pos"] = e.pos
            if abs(e.pos[0] - self.drag["start"][0]) + abs(e.pos[1] - self.drag["start"][1]) > 6:
                self.drag["moved"] = True

    def on_key(self, e):
        k = e.key
        if self.state == "menu":
            if k in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                self.new_game()
            elif k == pygame.K_ESCAPE and self.game.moves:
                self.state = "game"
            elif k == pygame.K_t:
                self.cycle_theme()
            return
        if self.promo is not None:
            if k == pygame.K_ESCAPE:
                self.promo = None
            elif k in (pygame.K_q, pygame.K_r, pygame.K_b, pygame.K_n):
                self.finish_promotion({pygame.K_q: QUEEN, pygame.K_r: ROOK, pygame.K_b: BISHOP, pygame.K_n: KNIGHT}[k])
            return
        if k == pygame.K_ESCAPE:
            if self.over_dialog:
                self.over_dialog = False
            elif self.selected is not None:
                self.selected, self.targets = None, []
            else:
                self.do_action(("menu",))
        elif k == pygame.K_n:
            if self.settings["mode"] == "puzzles" and not getattr(self, "puzzle_done", False):
                self.puzzle_index += 1                     # (N = the next puzzle, even if you haven't solved this one)
            self.new_game()
        elif k == pygame.K_p:
            self.cycle_pieces()
        elif k == pygame.K_u:
            self.undo()
        elif k == pygame.K_f:
            self.flipped = not self.flipped
        elif k == pygame.K_h:
            self.request_hint()
        elif k == pygame.K_s:
            self.save_pgn()
        elif k == pygame.K_m:
            self.do_action(("sound",))
        elif k == pygame.K_t:
            self.cycle_theme()
        elif k in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_HOME, pygame.K_END):
            n = len(self.game.moves)
            cur = n if self.view_ply is None else self.view_ply
            new = {pygame.K_LEFT: cur - 1, pygame.K_RIGHT: cur + 1, pygame.K_HOME: 0, pygame.K_END: n}[k]
            new = max(0, min(n, new))
            self.view_ply = None if new >= n else new
            self.selected, self.targets = None, []

    def on_press(self, pos):
        if self.state == "menu":
            for b, key, opt in self.menu_buttons:
                if b.rect.collidepoint(pos):
                    self.do_action(b.action)
                    return
            return
        if self.promo is not None:
            for rect, t in self.promo["rects"]:
                if rect.collidepoint(pos):
                    self.finish_promotion(t)
                    return
            self.promo = None
            return
        if self.over_dialog:
            for rect, act in self.over_buttons():
                if rect.collidepoint(pos):
                    if act == "new":
                        self.new_game()
                    else:
                        self.over_dialog = False
                    return
            return
        for b in self.buttons:
            if b.rect.collidepoint(pos):
                self.do_action(b.action)
                return
        if self.click_move_list(pos):
            return
        sq = self.square_at(pos)
        if sq is None or not self.can_move():
            if sq is not None and not self.live():
                self.say("Press End to go back to the game")
            return
        if self.selected is not None and sq in [m[1] for m in self.targets]:
            self.try_move(self.selected, sq)
            return
        piece = self.game.board.b[sq]
        if piece and (piece > 0) == (self.game.turn > 0):
            self.selected = sq
            self.targets = self.game.moves_from(sq)
            self.drag = {"sq": sq, "pos": pos, "start": pos, "moved": False}
        else:
            self.selected, self.targets = None, []

    def on_release(self, pos):
        d, self.drag = self.drag, None
        if not d or not d["moved"]:
            return
        sq = self.square_at(pos)
        if sq is not None and sq != d["sq"] and sq in [m[1] for m in self.targets]:
            self.try_move(d["sq"], sq)
        elif sq != d["sq"]:
            self.selected, self.targets = None, []
            if sq is not None:
                self.play("illegal")

    def try_move(self, frm, to):
        options = [m for m in self.targets if m[0] == frm and m[1] == to]
        if not options:
            return
        if len(options) > 1 or options[0][2]:                       # a pawn reaching the last rank: ask what to promote to
            self.open_promotion(frm, to)
        else:
            self.do_move(options[0])

    def open_promotion(self, frm, to):
        color = self.game.turn
        x, y = self.square_xy(to)
        down = y < self.BY + self.board_px // 2
        rects = []
        for i, t in enumerate((QUEEN, ROOK, BISHOP, KNIGHT)):
            ry = y + i * self.SQ if down else y - i * self.SQ
            rects.append((pygame.Rect(x, ry, self.SQ, self.SQ), t))
        self.promo = {"from": frm, "to": to, "rects": rects, "color": color}

    def finish_promotion(self, ptype):
        pr, self.promo = self.promo, None
        move = (pr["from"], pr["to"], ptype)
        if move in self.game.legal_moves():
            self.do_move(move)

    def over_buttons(self):
        cx, cy = self.BX + self.board_px // 2, self.BY + self.board_px // 2
        return [(pygame.Rect(cx - 150, cy + 38, 140, 46), "new"), (pygame.Rect(cx + 10, cy + 38, 140, 46), "review")]

    def move_list_rect(self):
        px = self.BX + self.board_px + 28
        return pygame.Rect(px, 150, 268, 250)

    def move_rows(self):
        rows, g = [], self.game
        for i in range(0, len(g.moves), 2):
            rows.append((i // 2 + 1, g.moves[i][1], g.moves[i + 1][1] if i + 1 < len(g.moves) else ""))
        return rows

    def click_move_list(self, pos):
        r = self.move_list_rect()
        if not r.collidepoint(pos) or not self.game.moves:
            return False
        row = (pos[1] - r.y - 4) // 24 + self.list_scroll
        rows = self.move_rows()
        if 0 <= row < len(rows):
            ply = row * 2 + (1 if pos[0] < r.x + 134 else 2)
            ply = min(ply, len(self.game.moves))
            self.view_ply = None if ply >= len(self.game.moves) else ply
            self.selected, self.targets = None, []
        return True

    # ------------------------------------------------------------------ drawing
    def sprite(self, ptype, color, size=None):
        size = size or self.SQ
        style = self.settings.get("pieces", "classic")
        key = ("piece", ptype, color, size, style)
        if key not in self.cache:
            self.cache[key] = piece_surface(ptype, color, size, style)
        return self.cache[key]

    def overlay(self, rgba, size=None):
        size = size or self.SQ
        key = ("ov", rgba, size)
        if key not in self.cache:
            sf = pygame.Surface((size, size), pygame.SRCALPHA)
            sf.fill(rgba)
            self.cache[key] = sf
        return self.cache[key]

    def dot(self, kind):
        key = ("dot", kind)
        if key not in self.cache:
            sf = pygame.Surface((self.SQ, self.SQ), pygame.SRCALPHA)
            c = self.SQ // 2
            if kind == "move":
                pygame.draw.circle(sf, (20, 20, 20, 90), (c, c), self.SQ // 7)
            else:
                pygame.draw.circle(sf, (20, 20, 20, 90), (c, c), self.SQ // 2 - 3, 7)
            self.cache[key] = sf
        return self.cache[key]

    def text(self, surface, s, font, color, pos, center=False, right=False):
        img = font.render(s, True, color)
        r = img.get_rect()
        if center:
            r.center = pos
        elif right:
            r.topright = pos
        else:
            r.topleft = pos
        surface.blit(img, r)
        return r

    def draw_button(self, surface, b, hover):
        col = tuple(min(255, c + 22) for c in b.color) if hover else b.color
        pygame.draw.rect(surface, (14, 16, 22), b.rect.move(0, 3), border_radius=9)
        pygame.draw.rect(surface, col, b.rect, border_radius=9)
        pygame.draw.rect(surface, tuple(min(255, c + 40) for c in col), b.rect, 1, border_radius=9)
        self.text(surface, b.label, self.f_small, TEXT, b.rect.center, center=True)

    def draw(self, surface):
        surface.fill(BG)
        if self.state == "menu":
            self.draw_menu(surface)
            return
        self.draw_board(surface)
        self.draw_panel(surface)
        if self.promo is not None:
            self.draw_promotion(surface)
        if self.over_dialog:
            self.draw_over(surface)

    def draw_menu(self, surface):
        cx = self.W // 2
        self.text(surface, "CHESS", make_font(76, True), GOLD, (cx, 60), center=True)
        self.text(surface, "a complete game of chess with a computer opponent", self.f_small, DIM, (cx, 112), center=True)
        mouse = pygame.mouse.get_pos()
        labels = {"mode": "OPPONENT", "side": "YOU PLAY", "level": "COMPUTER LEVEL", "theme": "BOARD COLOURS", "clock": "CHESS CLOCK (each player)", "pieces": "PIECES"}
        shown = set()
        for b, key, opt in self.menu_buttons:
            if key and key not in shown:
                shown.add(key)
                self.text(surface, labels[key], self.f_tiny, DIM, (cx, b.rect.y - 12), center=True)
            on = key and self.settings[key] == opt
            btn = Button(b.rect, b.label, b.action, (80, 130, 200) if on else (62, 66, 84) if key else b.color)
            self.draw_button(surface, btn, btn.rect.collidepoint(mouse))
            if on:
                pygame.draw.rect(surface, GOLD, b.rect, 2, border_radius=9)
        self.text(surface, "Click a piece (or drag it) to move.   Keys: U undo   F flip   H hint   S save   Esc menu", self.f_tiny, DIM, (cx, self.H - 16), center=True)

    def draw_board(self, surface):
        light, dark = THEMES[self.settings["theme"]]
        game = self.game
        n = len(game.moves)
        ply = n if self.view_ply is None else self.view_ply
        squares = game.snapshots[ply] if ply < len(game.snapshots) else game.board.b
        live = ply == n
        pygame.draw.rect(surface, (22, 24, 30), (self.BX - 10, self.BY - 10, self.board_px + 20, self.board_px + 20), border_radius=6)
        last = game.moves[ply - 1][0] if ply > 0 else None
        check_sq = None
        if live and game.board.in_check():
            check_sq = game.board.kpos[0 if game.board.turn == WHITE else 1]
        hide = set()
        if self.anim:
            hide |= self.anim["dest"]
        if self.drag and self.drag["moved"]:
            hide.add(self.drag["sq"])
        for s in range(64):
            x, y = self.square_xy(s)
            pygame.draw.rect(surface, dark if ((s & 7) + (s >> 3)) % 2 == 0 else light, (x, y, self.SQ, self.SQ))
        for s in range(64):
            x, y = self.square_xy(s)
            if last and s in (last[0], last[1]):
                surface.blit(self.overlay((255, 230, 70, 105)), (x, y))
            if live and s == self.selected:
                surface.blit(self.overlay((90, 200, 90, 130)), (x, y))
            if s == check_sq:
                pygame.draw.circle(surface, (230, 60, 60), (x + self.SQ // 2, y + self.SQ // 2), self.SQ // 2 - 2)
                pygame.draw.circle(surface, (255, 150, 150), (x + self.SQ // 2, y + self.SQ // 2), self.SQ // 2 - 12, 3)
        bottom_rank, left_file = (7 if self.flipped else 0), (7 if self.flipped else 0)
        for f in range(8):                                    # the file letters (along the bottom edge) and rank numbers (down the left edge)
            x, y = self.square_xy(bottom_rank * 8 + f)
            self.text(surface, "abcdefgh"[f], self.f_coord, light if (f + bottom_rank) % 2 == 0 else dark, (x + self.SQ - 12, y + self.SQ - 17))
        for r in range(8):
            x, y = self.square_xy(r * 8 + left_file)
            self.text(surface, str(r + 1), self.f_coord, light if (r + left_file) % 2 == 0 else dark, (x + 4, y + 3))
        for s in range(64):
            p = squares[s]
            if p and s not in hide:
                x, y = self.square_xy(s)
                surface.blit(self.sprite(abs(p), WHITE if p > 0 else BLACK), (x, y))
        if live and self.selected is not None:
            for m in self.targets:
                x, y = self.square_xy(m[1])
                surface.blit(self.dot("capture" if (game.board.b[m[1]] or (abs(game.board.b[m[0]]) == PAWN and (m[0] & 7) != (m[1] & 7))) else "move"), (x, y))
        if self.hint and self.now() < self.hint_until:
            for s in (self.hint[0], self.hint[1]):
                x, y = self.square_xy(s)
                surface.blit(self.overlay((60, 130, 230, 120)), (x, y))
            a, b = self.square_xy(self.hint[0]), self.square_xy(self.hint[1])
            pygame.draw.line(surface, (40, 100, 220), (a[0] + self.SQ // 2, a[1] + self.SQ // 2), (b[0] + self.SQ // 2, b[1] + self.SQ // 2), 6)
        if self.anim:
            t = min(1.0, (self.now() - self.anim["start"]) / self.anim["dur"])
            t = 1 - (1 - t) ** 2
            for piece, frm, to in self.anim["items"]:
                (x0, y0), (x1, y1) = self.square_xy(frm), self.square_xy(to)
                surface.blit(self.sprite(abs(piece), WHITE if piece > 0 else BLACK), (int(x0 + (x1 - x0) * t), int(y0 + (y1 - y0) * t)))
        if self.drag and self.drag["moved"]:
            p = squares[self.drag["sq"]]
            if p:
                surface.blit(self.sprite(abs(p), WHITE if p > 0 else BLACK), (self.drag["pos"][0] - self.SQ // 2, self.drag["pos"][1] - self.SQ // 2))
        if not live:
            self.text(surface, f"Reviewing move {ply} of {n}   (End: back to the game)", self.f_small, GOLD, (self.BX + self.board_px // 2, self.BY + self.board_px + 18), center=True)

    def draw_clock_bar(self, surface):
        """Under the board: the CHESS CLOCK, or which PUZZLE you're on."""
        y = self.BY + self.board_px + 12
        if self.settings["mode"] == "puzzles":
            n = len(self.puzzles_solved)
            self.text(surface, f"PUZZLE {self.puzzle_index + 1} of {len(PUZZLES)}  -  checkmate in {PUZZLES[self.puzzle_index][1]}   "
                               f"(solved {n})     N = next puzzle   H = hint", self.f_tiny, GOLD, (self.BX, y))
            return
        if self.clock is None:
            return
        for i, color in enumerate((WHITE, BLACK)):
            secs = int(math.ceil(self.clock[color]))
            running = self.game.turn == color and self.game.status() is None and self.game.moves
            low = secs <= 20
            r = pygame.Rect(self.BX + i * (self.board_px // 2 + 8), y - 4, self.board_px // 2 - 8, 30)
            pygame.draw.rect(surface, (90, 40, 40) if low and running else (60, 80, 60) if running else (34, 36, 44), r, border_radius=6)
            self.text(surface, f"{'WHITE' if color == WHITE else 'BLACK'}   {secs // 60}:{secs % 60:02d}", self.f_small,
                      (255, 150, 140) if low else TEXT, r.center, center=True)

    def draw_panel(self, surface):
        self.draw_clock_bar(surface)
        px = self.BX + self.board_px + 28
        game = self.game
        pygame.draw.rect(surface, PANEL, (px - 14, 14, self.W - px, self.H - 28), border_radius=12)
        self.text(surface, "CHESS", self.f_big, GOLD, (px, 20))
        st = game.status()
        if st is not None:
            kind, who = st
            msg = {"checkmate": f"CHECKMATE - {'White' if who == WHITE else 'Black'} wins", "resign": f"{'White' if who == WHITE else 'Black'} wins (resignation)",
                   "time": f"TIME'S UP - {'White' if who == WHITE else 'Black'} wins",
                   "stalemate": "STALEMATE - a draw", "draw": "DRAW - " + str(who)}[kind]
            col = GOLD
        elif self.ai_thinking and not self.ai_hint:
            msg, col = "Computer is thinking...", (140, 200, 255)
        elif game.board.in_check():
            msg, col = ("White" if game.turn == WHITE else "Black") + " is in CHECK!", (255, 120, 110)
        else:
            msg, col = ("White" if game.turn == WHITE else "Black") + " to move", TEXT
        self.text(surface, msg, self.f_small, col, (px, 76))
        if self.message and self.now() < self.message_until:
            self.text(surface, self.message, self.f_tiny, (170, 230, 170), (px, 100))
        white_cap, black_cap = game.captured()
        bal = game.material_balance()
        top_color = WHITE if self.flipped else BLACK
        for color, y in ((top_color, 122), (-top_color, 424)):
            name = ("White" if color == WHITE else "Black") + (" (you)" if self.settings["mode"] == "computer" and self.humans[color] else " (computer)" if self.settings["mode"] == "computer" else "")
            self.text(surface, name, self.f_tiny, DIM, (px, y - 2))
            caps = white_cap if color == WHITE else black_cap
            x = px + 130
            for t in caps:
                surface.blit(self.sprite(t, BLACK if color == WHITE else WHITE, 22), (x, y - 5))
                x += 15
            diff = bal if color == WHITE else -bal
            if diff > 0:
                self.text(surface, f"+{diff:g}", self.f_tiny, GOLD, (px + 250, y - 2), right=True)
        r = self.move_list_rect()
        pygame.draw.rect(surface, (30, 32, 40), r, border_radius=8)
        rows = self.move_rows()
        cur = len(game.moves) if self.view_ply is None else self.view_ply
        visible = (r.height - 8) // 24
        if self.view_ply is None and len(rows) > visible:
            self.list_scroll = max(0, len(rows) - visible)
        self.list_scroll = max(0, min(self.list_scroll, max(0, len(rows) - visible)))
        for i, (num, w, b) in enumerate(rows[self.list_scroll:self.list_scroll + visible]):
            y = r.y + 4 + i * 24
            ri = i + self.list_scroll
            self.text(surface, f"{num}.", self.f_tiny, DIM, (r.x + 8, y + 3))
            for j, (san, x) in enumerate(((w, r.x + 42), (b, r.x + 150))):             # (white's move, then black's)
                if not san:
                    continue
                ply = ri * 2 + j + 1
                if ply == cur:
                    pygame.draw.rect(surface, (70, 100, 160), (x - 6, y, 100, 22), border_radius=5)
                self.text(surface, san, self.f_small, TEXT, (x, y))
        if not rows:
            self.text(surface, "The moves will appear here", self.f_tiny, DIM, (r.centerx, r.centery), center=True)
        mouse = pygame.mouse.get_pos()
        for b in self.buttons:
            label = b.label
            if b.action[0] == "sound":
                label = "SOUND: " + ("ON" if self.sound_on else "OFF")
            elif b.action[0] == "theme":
                label = self.settings["theme"]
            self.draw_button(surface, Button(b.rect, label, b.action, b.color), b.rect.collidepoint(mouse))

    def draw_promotion(self, surface):
        pr = self.promo
        for rect, t in pr["rects"]:
            pygame.draw.rect(surface, (245, 245, 240), rect)
            pygame.draw.rect(surface, (60, 60, 70), rect, 2)
            surface.blit(self.sprite(t, pr["color"]), rect.topleft)
        r0, r3 = pr["rects"][0][0], pr["rects"][-1][0]
        pygame.draw.rect(surface, GOLD, pygame.Rect(min(r0.x, r3.x), min(r0.y, r3.y), self.SQ, self.SQ * 4), 3)

    def draw_over(self, surface):
        st = self.game.status()
        cx, cy = self.BX + self.board_px // 2, self.BY + self.board_px // 2
        box = pygame.Rect(cx - 210, cy - 120, 420, 220)
        shade = pygame.Surface((self.board_px, self.board_px), pygame.SRCALPHA)
        shade.fill((0, 0, 0, 120))
        surface.blit(shade, (self.BX, self.BY))
        pygame.draw.rect(surface, (24, 26, 34), box, border_radius=14)
        pygame.draw.rect(surface, GOLD, box, 3, border_radius=14)
        if st is not None:
            kind, who = st
            title = {"checkmate": "CHECKMATE", "resign": "RESIGNED", "time": "TIME'S UP", "stalemate": "STALEMATE", "draw": "DRAW"}[kind]
            sub = (f"{'White' if who == WHITE else 'Black'} wins!" if kind in ("checkmate", "resign", "time") else "The game is a draw." if kind == "stalemate" else str(who).capitalize())
            self.text(surface, title, self.f_big, GOLD, (cx, cy - 76), center=True)
            self.text(surface, sub, self.f_med, TEXT, (cx, cy - 22), center=True)
        mouse = pygame.mouse.get_pos()
        for rect, act in self.over_buttons():
            self.draw_button(surface, Button(rect, "NEW GAME" if act == "new" else "REVIEW", (act,), (60, 150, 90) if act == "new" else (70, 76, 98)), rect.collidepoint(mouse))


async def main():
    pygame.init()
    screen = pygame.display.set_mode((ChessApp.W, ChessApp.H))
    pygame.display.set_caption("Chess")
    app = ChessApp(sync_ai=True)                         # (website: no background threads in a browser - the computer thinks between frames)
    clock = pygame.time.Clock()
    while app.running:
        await asyncio.sleep(0)          # (website: let the browser breathe every frame)
        for event in pygame.event.get():
            app.handle(event)
        app.update()
        app.draw(screen)
        pygame.display.flip()
        clock.tick(60)
    app.cancel_ai()
    pygame.quit()


asyncio.run(main())