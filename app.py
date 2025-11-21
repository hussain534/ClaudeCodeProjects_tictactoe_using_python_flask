from flask import Flask, render_template, jsonify, session, request
import secrets
import uuid

app = Flask(__name__)
app.secret_key = secrets.token_hex(16)

# Store games for API access (in-memory)
games = {}

def check_winner(board):
    lines = [
        [0, 1, 2], [3, 4, 5], [6, 7, 8],  # rows
        [0, 3, 6], [1, 4, 7], [2, 5, 8],  # cols
        [0, 4, 8], [2, 4, 6]              # diagonals
    ]
    for a, b, c in lines:
        if board[a] and board[a] == board[b] == board[c]:
            return board[a]
    if all(board):
        return 'draw'
    return None

# ============ Web UI Routes ============

@app.route('/')
def index():
    session['board'] = [None] * 9
    session['turn'] = 'X'
    return render_template('index.html')

@app.route('/move/<int:pos>')
def move(pos):
    board = session.get('board', [None] * 9)
    turn = session.get('turn', 'X')

    if board[pos] or check_winner(board):
        return jsonify({'error': 'Invalid move'})

    board[pos] = turn
    session['board'] = board
    winner = check_winner(board)

    if not winner:
        session['turn'] = 'O' if turn == 'X' else 'X'

    return jsonify({
        'board': board,
        'turn': session.get('turn'),
        'winner': winner
    })

@app.route('/reset')
def reset():
    session['board'] = [None] * 9
    session['turn'] = 'X'
    return jsonify({'board': session['board'], 'turn': 'X'})

# ============ REST API ============

@app.route('/api/games', methods=['POST'])
def api_create_game():
    """Create a new game and return game_id"""
    game_id = str(uuid.uuid4())[:8]
    games[game_id] = {'board': [None] * 9, 'turn': 'X', 'winner': None}
    return jsonify({'game_id': game_id, **games[game_id]}), 201

@app.route('/api/games/<game_id>', methods=['GET'])
def api_get_game(game_id):
    """Get current game state"""
    if game_id not in games:
        return jsonify({'error': 'Game not found'}), 404
    return jsonify({'game_id': game_id, **games[game_id]})

@app.route('/api/games/<game_id>/move', methods=['POST'])
def api_move(game_id):
    """Make a move. Body: {"position": 0-8}"""
    if game_id not in games:
        return jsonify({'error': 'Game not found'}), 404

    game = games[game_id]
    data = request.get_json()

    if not data or 'position' not in data:
        return jsonify({'error': 'Position required'}), 400

    pos = data['position']
    if not (0 <= pos <= 8):
        return jsonify({'error': 'Position must be 0-8'}), 400

    if game['winner']:
        return jsonify({'error': 'Game already over'}), 400

    if game['board'][pos]:
        return jsonify({'error': 'Cell already taken'}), 400

    game['board'][pos] = game['turn']
    game['winner'] = check_winner(game['board'])

    if not game['winner']:
        game['turn'] = 'O' if game['turn'] == 'X' else 'X'

    return jsonify({'game_id': game_id, **game})

@app.route('/api/games/<game_id>/reset', methods=['POST'])
def api_reset_game(game_id):
    """Reset an existing game"""
    if game_id not in games:
        return jsonify({'error': 'Game not found'}), 404

    games[game_id] = {'board': [None] * 9, 'turn': 'X', 'winner': None}
    return jsonify({'game_id': game_id, **games[game_id]})

@app.route('/api/games', methods=['GET'])
def api_list_games():
    """List all active games"""
    return jsonify({'games': list(games.keys())})

if __name__ == '__main__':
    app.run(debug=True)
