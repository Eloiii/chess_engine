import chess
from tables import *

global_board = chess.Board()
values = {
    chess.PAWN: 100,
    chess.KNIGHT: 320,
    chess.BISHOP: 330,
    chess.ROOK: 500,
    chess.QUEEN: 900,
    chess.KING: 20000
}

checkmate_value = 9999

def get_score_diff(board: chess.Board) -> int:
    wp = len(board.pieces(chess.PAWN, chess.WHITE)) * values[chess.PAWN]
    bp = len(board.pieces(chess.PAWN, chess.BLACK)) * values[chess.PAWN]
    wn = len(board.pieces(chess.KNIGHT, chess.WHITE)) * values[chess.KNIGHT]
    bn = len(board.pieces(chess.KNIGHT, chess.BLACK)) * values[chess.KNIGHT]
    wb = len(board.pieces(chess.BISHOP, chess.WHITE)) * values[chess.BISHOP]
    bb = len(board.pieces(chess.BISHOP, chess.BLACK)) * values[chess.BISHOP]
    wr = len(board.pieces(chess.ROOK, chess.WHITE)) * values[chess.ROOK]
    br = len(board.pieces(chess.ROOK, chess.BLACK)) * values[chess.ROOK]
    wq = len(board.pieces(chess.QUEEN, chess.WHITE)) * values[chess.QUEEN]
    bq = len(board.pieces(chess.QUEEN, chess.BLACK)) * values[chess.QUEEN]

    return (bp-wp) + (bn-wn) + (bb-wb) + (br-wr) + (bq-wq)
def is_endgame(board: chess.Board) -> bool:
    material = 0


    for piece_type, val in values.items():
        material += val * (
            len(board.pieces(piece_type, chess.WHITE)) +
            len(board.pieces(piece_type, chess.BLACK))
        )

    return material <= 1400

def get_king_safety(board: chess.Board, color: chess.Color) -> int:
    defense_score = 0
    king_square = board.king(color)
    king_file = chess.square_file(king_square)
    king_rank = chess.square_rank(king_square)
    for i in range(-1, 2):
        for j in range (-1, 2):
            nf = king_file + i
            nr = king_rank + i
            def_square = chess.square(nf, nr)
            if def_square < 0 or def_square > 63:
                continue
            if board.piece_at(def_square) == chess.Piece(chess.KING, color):
                continue
            defender = board.piece_at(def_square)
            if defender is None or defender.color != color:
                continue
            if defender.piece_type == chess.PAWN:
                if color == chess.WHITE:
                    if nr == king_rank + 1:
                        defense_score += 5 #pawn shield
                    else:
                        defense_score += 1
                if color == chess.BLACK:
                    if nr == king_rank - 1:
                        defense_score += 5 #pawn shield
                    else:
                        defense_score += 1
            elif defender.piece_type in [chess.KNIGHT, chess.BISHOP]:
                defense_score += 3
            else:
                defense_score += 1
    
    king_attackers = board.attackers(not color, king_square)
    defense_score -= len(king_attackers) * 20

    if not is_endgame(board):
        nb_empty_right = 0
        nb_empty_left = 0
        right_file = king_file + 1
        left_file = king_file - 1
        
        if right_file <= 7:
            for rank in range(0,8):
                square = chess.square(right_file, rank)
                piece = board.piece_at(square)
                if piece is None:
                    nb_empty_right += 1

        if left_file <= 7:
            for rank in range(0,8):
                square = chess.square(left_file, rank)
                piece = board.piece_at(square)
                if piece is None:
                    nb_empty_left += 1

        if nb_empty_right == 8:
            if color == chess.WHITE:
                defense_score -= 10
            else:
                defense_score += 10

        if nb_empty_left == 8:
            if color == chess.WHITE:
                defense_score -= 10
            else:
                defense_score += 10

    return defense_score

def rook_open_bonus(board: chess.Board, color: chess.Color) -> int:
    rooks = board.pieces(chess.ROOK, color)

    score = 0

    for rook in rooks:
        free_square = 0
        file =  chess.square_file(rook)
        for rank in range(0, 8):
            square = chess.square(file, rank)
            piece = board.piece_at(square)
            if piece is None:
                free_square += 1
            elif piece.piece_type == chess.PAWN:
                free_square += 0.5
        
        if free_square == 7:
            score += 20
        if free_square == 6.5:
            score += 10
    
    return score

def passed_pawns_bonus(board: chess.Board, color: chess.Color) -> int:
    pawns = board.pieces(chess.PAWN, color)
    opp_pawns = board.pieces(chess.PAWN, not color)
    opp_pawns_files = [chess.square_file(p) for p in opp_pawns]

    score = 0

    for pawn in pawns:
        file = chess.square_file(pawn)
        if len(list({file, file - 1, file + 1} & set(opp_pawns_files))) == 0:
            score += 30
    return score
        
def game_phase(board: chess.Board) -> int:
    phase_weights = {
        chess.PAWN:   0,
        chess.KNIGHT: 1,
        chess.BISHOP: 1,
        chess.ROOK:   2,
        chess.QUEEN:  4,
    }
    phase = 0
    max_phase = 24 #start of the game

    for piece_type, weight in phase_weights.items():
        phase += weight * (
            len(board.pieces(piece_type, chess.WHITE)) +
            len(board.pieces(piece_type, chess.BLACK))
        )

    phase = max_phase - phase
    phase = (phase * 256) // max_phase
    return phase

def king_tapered_eval(board: chess.Board) -> int:
    phase = game_phase(board)

    white_sq = board.king(chess.WHITE)
    black_sq = board.king(chess.BLACK)

    w_open = kingstable_opening[white_sq]
    b_open = kingstable_opening[chess.square_mirror(black_sq)]

    w_end = kingstable_endgame[white_sq]
    b_end = kingstable_endgame[chess.square_mirror(black_sq)]

    w_eval = (w_open * (256 - phase) + w_end * phase) // 256
    b_eval = (b_open * (256 - phase) + b_end * phase) // 256

    return round(w_eval - b_eval)
def evaluate(board: chess.Board) -> int:

    if board.is_checkmate():
        if board.turn:
            return -9999
        else:
            return 9999
    
    if board.is_stalemate():
        return 0
    
    if board.is_insufficient_material():
        return 0
    
    wp = len(board.pieces(chess.PAWN, chess.WHITE))
    bp = len(board.pieces(chess.PAWN, chess.BLACK))
    wn = len(board.pieces(chess.KNIGHT, chess.WHITE))
    bn = len(board.pieces(chess.KNIGHT, chess.BLACK))
    wb = len(board.pieces(chess.BISHOP, chess.WHITE))
    bb = len(board.pieces(chess.BISHOP, chess.BLACK))
    wr = len(board.pieces(chess.ROOK, chess.WHITE))
    br = len(board.pieces(chess.ROOK, chess.BLACK))
    wq = len(board.pieces(chess.QUEEN, chess.WHITE))
    bq = len(board.pieces(chess.QUEEN, chess.BLACK))
    
    material = values[chess.PAWN]*(wp-bp)+values[chess.KNIGHT]*(wn-bn)+values[chess.BISHOP]*(wb-bb)+values[chess.ROOK]*(wr-br)+values[chess.QUEEN]*(wq-bq)
    
    pawnsq = sum([pawntable[i] for i in board.pieces(chess.PAWN, chess.WHITE)])
    pawnsq= pawnsq + sum([-pawntable[chess.square_mirror(i)] 
                                    for i in board.pieces(chess.PAWN, chess.BLACK)])
    knightsq = sum([knightstable[i] for i in board.pieces(chess.KNIGHT, chess.WHITE)])
    knightsq = knightsq + sum([-knightstable[chess.square_mirror(i)] 
                                    for i in board.pieces(chess.KNIGHT, chess.BLACK)])
    bishopsq= sum([bishopstable[i] for i in board.pieces(chess.BISHOP, chess.WHITE)])
    bishopsq= bishopsq + sum([-bishopstable[chess.square_mirror(i)] 
                                    for i in board.pieces(chess.BISHOP, chess.BLACK)])
    rooksq = sum([rookstable[i] for i in board.pieces(chess.ROOK, chess.WHITE)]) 
    rooksq = rooksq + sum([-rookstable[chess.square_mirror(i)] 
                                    for i in board.pieces(chess.ROOK, chess.BLACK)])
    queensq = sum([queenstable[i] for i in board.pieces(chess.QUEEN, chess.WHITE)]) 
    queensq = queensq + sum([-queenstable[chess.square_mirror(i)] 
                                    for i in board.pieces(chess.QUEEN, chess.BLACK)])
    
    kingsq = king_tapered_eval(board)
    
    eval = material + pawnsq + knightsq + bishopsq+ rooksq+ queensq + kingsq

    mobility = len(list(board.legal_moves))

    eval += mobility if board.turn else -mobility

    eval += get_king_safety(board, chess.WHITE) * 10 - get_king_safety(board, chess.BLACK) * 10
    
    if wb >= 2: eval += 30
    if bb >= 2: eval -= 30

    eval += rook_open_bonus(board, chess.WHITE)
    eval -= rook_open_bonus(board, chess.BLACK)

    eval += passed_pawns_bonus(board, chess.WHITE)
    eval -= passed_pawns_bonus(board, chess.BLACK)

    return eval

def ordered_moves(board: chess.Board):
    moves = list(board.legal_moves)

    def move_score(m: chess.Move):
        # MVV-LVA heuristic
        if board.is_capture(m):
            attacker = board.piece_at(m.from_square)
            attacker_type = attacker.piece_type if attacker is not None else 0

            if board.is_en_passant(m):
                # In en passant, captured pawn is on same file as to_square, rank of from_square
                captured_square = chess.square(
                    chess.square_file(m.to_square),
                    chess.square_rank(m.from_square)
                )
                victim = board.piece_at(captured_square)
            else:
                victim = board.piece_at(m.to_square)

            victim_type = victim.piece_type if victim is not None else 0

            game_score = get_score_diff(board)
            base_bonus = 1000 if (game_score >= 0 and board.turn) or (game_score <= 0 and not board.turn) else 200

            return base_bonus + (10 * victim_type + (6 - attacker_type))

        # promotions
        if m.promotion:
            return 900 + m.promotion

        # check
        board.push(m)
        is_check = board.is_check()
        board.pop()
        if is_check:
            return 500

        return 0

    return sorted(moves, key=move_score, reverse=True)

def minimax(board: chess.Board, depth: int, alpha: int, beta: int, maximizing: bool):
    if depth == 0 or board.is_game_over():
        return evaluate(board)

    if maximizing:
        max_eval = -checkmate_value
        for move in ordered_moves(board):
            board.push(move)
            eval = minimax(board, depth - 1, alpha, beta, False)
            board.pop()

            if eval > max_eval:
                max_eval = eval

            alpha = max(alpha, eval)
            if beta <= alpha:
                break  # beta cutoff

        return max_eval

    else:
        min_eval = checkmate_value
        for move in ordered_moves(board):
            board.push(move)
            eval = minimax(board, depth - 1, alpha, beta, True)
            board.pop()

            if eval < min_eval:
                min_eval = eval

            beta = max(beta, eval)
            if beta <= alpha:
                break  # alpha cutoff

        return min_eval

def find_best_move(board: chess.Board, depth: int):
    if board.turn == chess.WHITE:
        best_eval = -1_000_000
        maximize = True
    else:
        best_eval = 1_000_000
        maximize = False

    best_move = None

    for move in ordered_moves(board):
        #print(move)
        board.push(move)
        move_eval = minimax(board, depth - 1, -checkmate_value, checkmate_value, board.turn)
        #print(move_eval)
        board.pop()

        if maximize:
            if move_eval > best_eval:
                best_eval = move_eval
                best_move = move
        else:
            if move_eval < best_eval:
                best_eval = move_eval
                best_move = move
            
    return best_move, best_eval


while not global_board.is_game_over():
    best_move, best_eval = find_best_move(global_board, 3)
    global_board.push(best_move)
    print(global_board)
    print(best_eval)
    move = input('move')
    global_board.push_san(move)
