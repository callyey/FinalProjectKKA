import os
import pygame
import random
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSET_DIR = os.path.join(BASE_DIR, "assets")

# CONFIG
WINDOW_W, WINDOW_H = 1200, 800
FPS = 30
BG_COLOR = (245, 248, 240)
PANEL_COLOR = (214, 225, 198)
PANEL_BORDER = (200, 210, 180)
CARD_BACK_COLOR = (255, 239, 194)
FLIP_COLOR = (255, 255, 255)
MATCH_COLOR_PLAYER = (183, 237, 193)
MATCH_COLOR_AI = (191, 215, 255)
TEXT_COLOR = (58, 58, 58)
TEXT_SECONDARY = (120, 120, 120)
TURN_COLOR_PLAYER = (93, 164, 255)
TURN_COLOR_AI = (255, 138, 138)

STATE_MENU = "menu"
STATE_RULES = "rules"
STATE_DIFFICULTY = "difficulty"
STATE_GAME = "game"

game_state = STATE_MENU

DELAY = 0.7  # seconds to show two flipped cards before resolving
AVOID_REPEAT_ATTEMPTS = 6  # attempts to avoid repeating last failed pair

pygame.init()
screen = pygame.display.set_mode((WINDOW_W, WINDOW_H))
pygame.display.set_caption("Memory Game")
clock = pygame.time.Clock()
font = pygame.font.SysFont(None, 36)
big_font = pygame.font.SysFont(None, 60)

# HELPERS
def draw_text_center(text, y, fnt, color=TEXT_COLOR):
    surf = fnt.render(text, True, color)
    rect = surf.get_rect(center=(WINDOW_W // 2, y))
    screen.blit(surf, rect)

def draw_text_left(text, x, y, fnt, color=TEXT_COLOR):
    surf = fnt.render(text, True, color)
    screen.blit(surf, (x, y))

def draw_panel(x, y, w, h, radius=18):
    rect = pygame.Rect(x, y, w, h)
    pygame.draw.rect(screen, PANEL_COLOR, rect, border_radius=radius)
    pygame.draw.rect(screen, PANEL_BORDER, rect, 2, border_radius=radius)

# LOAD IMAGES
def load_all_images():
    imgs = []
    valid_ext = (".png", ".jpg", ".jpeg", ".bmp", ".gif")

    if not os.path.isdir(ASSET_DIR):
        print("!! ERROR: folder 'assets' tidak ditemukan.")
        return imgs

    for f in sorted(os.listdir(ASSET_DIR)):
        if f.lower().endswith(valid_ext):
            try:
                img = pygame.image.load(os.path.join(ASSET_DIR, f)).convert_alpha()
                imgs.append(img)
            except Exception as e:
                print(f"Warning: gagal load {f}: {e}")
    return imgs

# CREATE GRID
def create_grid(n, images):
    needed = (n * n) // 2

    imgs = images[:]  # copy
    if len(imgs) < needed:
        print("Warning: jumlah gambar kurang; membuat placeholder.")
        for k in range(needed - len(imgs)):
            s = pygame.Surface((128,128), pygame.SRCALPHA)
            s.fill(((120 + k*20) % 255, (100 + k*30) % 255, (140 + k*40) % 255))
            imgs.append(s)

    imgs = imgs[:needed]
    cards = []
    for idx, surf in enumerate(imgs):
        cards.append((idx, surf))
        cards.append((idx, surf))
    random.shuffle(cards)

    grid = [[cards[i*n + j] for j in range(n)] for i in range(n)]
    revealed = [[False]*n for _ in range(n)]
    matched  = [[None]*n for _ in range(n)]
    return grid, revealed, matched

# LAYOUT / AUTO-FIT
def compute_layout(n, window_w=WINDOW_W, window_h=WINDOW_H):
    margin_x = 40
    header_h = 140
    bottom_h = 40
    gap = max(6, int(min(window_w, window_h) * 0.01))

    max_w = window_w - 2*margin_x
    max_h = window_h - header_h - bottom_h

    card_w = (max_w - (n - 1) * gap) / n
    card_h = (max_h - (n - 1) * gap) / n

    card = int(max(40, min(card_w, card_h)))

    grid_w = n * card + (n - 1) * gap
    grid_h = n * card + (n - 1) * gap

    start_x = (window_w - grid_w) // 2
    start_y_centered = header_h + (max_h - grid_h) // 2

    y_offset = -30
    start_y = start_y_centered + y_offset

    min_top = 80
    if start_y < min_top:
        start_y = min_top
    if start_y + grid_h > window_h - bottom_h:
        start_y = window_h - bottom_h - grid_h
        if start_y < header_h:
            start_y = header_h

    return card, gap, start_x, start_y, grid_w, grid_h

# DRAW GRID
def draw_grid(grid, revealed, matched, card, gap, start_x, start_y):
    n = len(grid)
    inner_pad = max(6, int(card * 0.1))
    for i in range(n):
        for j in range(n):
            x = start_x + j * (card + gap)
            y = start_y + i * (card + gap)
            rect = pygame.Rect(x, y, card, card)

            if matched[i][j] == "player":
                color = MATCH_COLOR_PLAYER
            elif matched[i][j] == "AI":
                color = MATCH_COLOR_AI
            elif revealed[i][j]:
                color = FLIP_COLOR
            else:
                color = CARD_BACK_COLOR

            pygame.draw.rect(screen, color, rect)

            if revealed[i][j] or matched[i][j] is not None:
                img_id, surf = grid[i][j]
                img_w = max(1, card - inner_pad*2)
                img_h = img_w
                try:
                    img_scaled = pygame.transform.smoothscale(surf, (img_w, img_h))
                except Exception:
                    img_scaled = pygame.transform.scale(surf, (img_w, img_h))
                screen.blit(img_scaled, (x + inner_pad, y + inner_pad))

            pygame.draw.rect(screen, (0,0,0), rect, 2)

# AI helpers
def pick_memory_pair(memory, matched):
    for img_id, positions in memory.items():
        p2 = [p for p in positions if matched[p[0]][p[1]] is None]
        if len(p2) >= 2:
            return p2[0], p2[1]
    return None, None

def pick_random_two_unseen(grid, revealed, matched, avoid_pair=None):
    n = len(grid)
    options = [(i,j) for i in range(n) for j in range(n) if matched[i][j] is None and not revealed[i][j]]
    if len(options) >= 2:
        for _ in range(AVOID_REPEAT_ATTEMPTS):
            s1, s2 = random.sample(options, 2)
            pair = frozenset({s1, s2})
            if avoid_pair is None or pair != avoid_pair:
                return [s1, s2]
        return random.sample(options, 2)
    elif len(options) == 1:
        remaining = [(i,j) for i in range(n) for j in range(n) if matched[i][j] is None and (i,j) != options[0]]
        if remaining:
            return [options[0], random.choice(remaining)]
        else:
            return [options[0], options[0]]
    else:
        remaining = [(i,j) for i in range(n) for j in range(n) if matched[i][j] is None]
        if len(remaining) >= 2:
            return random.sample(remaining, 2)
        elif len(remaining) == 1:
            return [remaining[0], remaining[0]]
        else:
            return [None, None]
        
def ai_use_memory(level):
    if level == 1:
        return random.random() < 0.3
    elif level == 2:
        return random.random() < 0.6
    else:
        return True

# MENU
def main_menu():
    btn_w, btn_h = 260, 56
    cx = WINDOW_W // 2

    start = pygame.Rect(cx - btn_w//2, 360, btn_w, btn_h)
    rules = pygame.Rect(cx - btn_w//2, 430, btn_w, btn_h)
    exitb = pygame.Rect(cx - btn_w//2, 500, btn_w, btn_h)

    while True:
        mouse = pygame.mouse.get_pos()
        screen.fill(BG_COLOR)

        draw_panel(cx - 360, 120, 720, 560, 24)

        draw_text_center("Memory Game", 200, big_font)
        
        def btn(rect, text, danger=False):
            color = (120, 170, 150) if danger else (155, 195, 180)
            pygame.draw.rect(screen, color, rect, border_radius=14)
            t = font.render(text, True, (255,255,255))
            screen.blit(t, t.get_rect(center=rect.center))

        btn(start, "Start")
        btn(rules, "Rules")
        btn(exitb, "Exit", True)

        pygame.display.flip()

        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                return "exit"
            if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                if start.collidepoint(e.pos): return "start"
                if rules.collidepoint(e.pos): return "rules"
                if exitb.collidepoint(e.pos): return "exit"

        clock.tick(FPS)

def rules_screen():
    back = pygame.Rect(40, 40, 140, 48)
    lines = [
        "HOW TO PLAY",
        "- Flip 2 cards each turn",
        "- Matching pair gives 1 point",
        "- Beat AI to level up!",
        "- If AI wins, game over",
    ]

    while True:
        screen.fill(BG_COLOR)
        draw_panel(120, 120, 960, 560, 24)

        pygame.draw.rect(screen, (128, 189, 240), back, border_radius=14)
        pygame.draw.rect(screen, (255,255,255), back, 2, border_radius=14)
        draw_text_left("Back", back.x+40, back.y+10, font, (255,255,255))

        y = 170
        for i,t in enumerate(lines):
            f = big_font if i == 0 else font
            draw_text_left(t, 160, y, f)
            y += 48 if i == 0 else 32

        pygame.display.flip()

        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                return "exit"
            if e.type == pygame.MOUSEBUTTONDOWN and back.collidepoint(e.pos):
                return "back"

        clock.tick(FPS)

def difficulty_screen():
    cx = WINDOW_W // 2
    selected = 4

    opt_w, opt_h = 180, 56
    gap = 24

    opt4 = pygame.Rect(cx - opt_w*1.5 - gap, 360, opt_w, opt_h)
    opt6 = pygame.Rect(cx - opt_w*0.5, 360, opt_w, opt_h)
    opt8 = pygame.Rect(cx + opt_w*0.5 + gap, 360, opt_w, opt_h)

    back = pygame.Rect(cx - 260, 460, 120, 56)
    confirm = pygame.Rect(cx + 20, 460, 240, 56)

    BTN_IDLE = (185, 205, 175)
    BTN_HOVER = (155, 195, 180)
    BTN_ACTIVE = (120, 170, 150)

    while True:
        mouse = pygame.mouse.get_pos()
        screen.fill(BG_COLOR)
        draw_panel(cx - 360, 120, 720, 560, 24)

        draw_text_center("Select Difficulty", 260, big_font)

        for r, label, v in [(opt4,"4 x 4",4),(opt6,"6 x 6",6),(opt8,"8 x 8",8)]:
            hovered = r.collidepoint(mouse)

            if selected == v:
                col = BTN_ACTIVE
            elif hovered:
                col = BTN_HOVER
            else:
                col = BTN_IDLE

            pygame.draw.rect(screen, col, r, border_radius=12)
            pygame.draw.rect(screen, (255,255,255), r, 2, border_radius=12)

            text_color = (255,255,255) if selected == v else TEXT_COLOR
            txt = font.render(label, True, text_color)
            screen.blit(txt, txt.get_rect(center=r.center))

        pygame.draw.rect(screen, (128, 189, 240), back, border_radius=14)
        pygame.draw.rect(screen, (255,255,255), back, 2, border_radius=14)
        txt = font.render("Back", True, (255,255,255))
        screen.blit(txt, txt.get_rect(center=back.center))

        pygame.draw.rect(screen, (240, 128, 128), confirm, border_radius=14)
        pygame.draw.rect(screen, (255,255,255), confirm, 2, border_radius=14)
        txt = font.render("Confirm & Start", True, (255,255,255))
        screen.blit(txt, txt.get_rect(center=confirm.center))

        pygame.display.flip()

        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                return None

            if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                if back.collidepoint(e.pos):
                    return "back"
                elif opt4.collidepoint(e.pos):
                    selected = 4
                elif opt6.collidepoint(e.pos):
                    selected = 6
                elif opt8.collidepoint(e.pos):
                    selected = 8
                elif confirm.collidepoint(e.pos):
                    return selected

        clock.tick(FPS)

def game_over_screen():
    btn_w, btn_h = 260, 56
    cx = WINDOW_W // 2

    back_menu = pygame.Rect(cx - btn_w//2, 420, btn_w, btn_h)
    exitb = pygame.Rect(cx - btn_w//2, 500, btn_w, btn_h)

    while True:
        mouse = pygame.mouse.get_pos()
        screen.fill(BG_COLOR)

        draw_panel(cx - 360, 200, 720, 360, 24)

        draw_text_center("GAME OVER", 260, big_font, TURN_COLOR_AI)
        draw_text_center("AI Wins!", 310, font, TEXT_SECONDARY)

        def btn(rect, text, danger=False):
            color = TURN_COLOR_AI if danger else TURN_COLOR_PLAYER
            pygame.draw.rect(screen, color, rect, border_radius=14)
            pygame.draw.rect(screen, (255,255,255), rect, 2, border_radius=14)
            t = font.render(text, True, (255,255,255))
            screen.blit(t, t.get_rect(center=rect.center))

        btn(back_menu, "Back to Menu")
        btn(exitb, "Exit", True)

        pygame.display.flip()

        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                return "exit"
            if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                if back_menu.collidepoint(e.pos):
                    return "menu"
                if exitb.collidepoint(e.pos):
                    return "exit"

        clock.tick(FPS)

# MAIN GAME
def main():
    images = load_all_images()
    if not images:
        print("No images found in 'assets'. Exiting.")
        pygame.quit()
        sys.exit()

    while True:
        action = main_menu()
        if action == "exit":
            pygame.quit(); sys.exit()

        if action == "rules":
            r = rules_screen()
            if r == "exit":
                pygame.quit(); sys.exit()
            # setelah rules, balik lagi ke menu
            continue

        # action == "start"
        result = difficulty_screen()

        if result == "back":
            # balik lagi ke menu
            continue
        elif result is None:
            pygame.quit(); sys.exit()
        else:
            n = result
            break  # keluar dari loop menu, lanjut game


    ai_level = 1 # level awal
    MAX_AI_LEVEL = 3

    grid, revealed, matched = create_grid(n, images)
    card, gap, start_x, start_y, grid_w, grid_h = compute_layout(n)

    memory = {}
    flip_buffer = []
    resolve_start = None
    resolve_duration_ms = int(DELAY * 1000)

    player_turn = True
    score_player = 0
    score_ai = 0
    player_moves = 0

    ai_think_timer = None
    ai_steps = []
    last_failed_pair = None

    running = True
    while running:
        now_ms = pygame.time.get_ticks()

        # quick endgame check 
        all_matched_flag = all(all(cell is not None for cell in row) for row in matched)
        if all_matched_flag:
            if score_player > score_ai:
                ai_level += 1
                if ai_level > MAX_AI_LEVEL:
                    ai_level = MAX_AI_LEVEL

                result_text = "ROUND CLEARED!"
                level_text = f"Level {ai_level}"
                player_moves = 0

            elif score_player == score_ai:
                result_text = "IT'S A TIE!"
                level_text = f"Level stay in level {ai_level}"
                player_moves = 0

            else:
                action = game_over_screen()
                if action == "menu":
                    return
                else:
                    pygame.quit()
                    sys.exit()
            
            grid, revealed, matched = create_grid(n, images)
            memory.clear()
            flip_buffer.clear()
            resolve_start = None
            player_turn = True
            score_player = 0
            score_ai = 0
            last_failed_pair = None

            screen.fill(BG_COLOR)
            draw_text_center(result_text, WINDOW_H//2 - 40, big_font)
            draw_text_center(level_text, WINDOW_H//2 + 20, font)
            pygame.display.flip()
            pygame.time.delay(2000)
            continue

        # EVENT HANDLING
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                pygame.quit(); sys.exit()

            if player_turn and resolve_start is None:
                if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                    mx, my = e.pos
                    if not (start_x <= mx <= start_x + grid_w and start_y <= my <= start_y + grid_h):
                        continue
                    j = (mx - start_x) // (card + gap)
                    i = (my - start_y) // (card + gap)
                    if not (0 <= i < n and 0 <= j < n):
                        continue
                    ox = start_x + j * (card + gap)
                    oy = start_y + i * (card + gap)
                    if not (ox <= mx <= ox + card and oy <= my <= oy + card):
                        continue
                    i = int(i); j = int(j)
                    if (i, j) in flip_buffer:
                        continue
                    if matched[i][j] is None and not revealed[i][j]:
                        revealed[i][j] = True
                        flip_buffer.append((i, j))
                        img_id, _ = grid[i][j]
                        if img_id not in memory:
                            memory[img_id] = [(i,j)]
                        else:
                            if (i,j) not in memory[img_id]:
                                memory[img_id].append((i,j))

                        if len(flip_buffer) == 2:
                            resolve_start = now_ms

        # DRAW
        screen.fill(BG_COLOR)

        draw_text_center(
            "Player Turn" if player_turn else "AI Turn",
            70,
            font,
            TURN_COLOR_PLAYER if player_turn else TURN_COLOR_AI
        )

        draw_grid(grid, revealed, matched, card, gap, start_x, start_y)
        info_x = start_x + grid_w + 30
        info_y = start_y

        level_name = "Easy" if ai_level==1 else "Medium" if ai_level==2 else "Hard"
        level_color = (34, 195, 34) if ai_level == 1 else (51, 112, 204) if ai_level == 2 else (230, 66, 25)

        draw_text_left(f"Level      : {level_name}", info_x, info_y + 60, font, level_color)
        draw_text_left(f"Player Score : {score_player}", info_x, info_y + 100, font)
        draw_text_left(f"AI Score   : {score_ai}", info_x, info_y + 140, font)
        draw_text_left(f"Player Moves : {player_moves}", info_x, info_y + 180, font)

        pygame.display.flip()

        # RESOLVE PLAYER
        if resolve_start is not None and player_turn:
            if pygame.time.get_ticks() - resolve_start >= resolve_duration_ms:
                player_moves += 1
                if len(flip_buffer) >= 2:
                    (a,b), (c,d) = flip_buffer[0], flip_buffer[1]
                    if grid[a][b][0] == grid[c][d][0]:
                        matched[a][b] = "player"
                        matched[c][d] = "player"
                        score_player += 1
                        if last_failed_pair and frozenset({(a,b),(c,d)}) == last_failed_pair:
                            last_failed_pair = None
                    else:
                        revealed[a][b] = False
                        revealed[c][d] = False
                flip_buffer = []
                resolve_start = None
                player_turn = False
                ai_think_timer = pygame.time.get_ticks() + 400
                ai_steps = []

        # AI TURN
        if not player_turn:
            if ai_think_timer is not None and pygame.time.get_ticks() < ai_think_timer:
                pass
            else:
                if not ai_steps:
                    use_memory = ai_use_memory(ai_level)

                    if use_memory:
                        p1, p2 = pick_memory_pair(memory, matched)
                    else:
                        p1, p2 = (None, None)

                    if p1 and p2:
                        if matched[p1[0]][p1[1]] is None and matched[p2[0]][p2[1]] is None:
                            ai_steps = [p1, p2]
                        else:
                            ai_steps = []
                    else:
                        s1, s2 = pick_random_two_unseen(grid, revealed, matched, avoid_pair=last_failed_pair)
                        if s1 is None:
                            player_turn = True
                            ai_think_timer = None
                            ai_steps = []
                        else:
                            ai_steps = [s1, s2]
                    if ai_steps:
                        ai_think_timer = pygame.time.get_ticks() + 100

                elif ai_steps:
                    if pygame.time.get_ticks() >= ai_think_timer:
                        pos = ai_steps.pop(0)
                        if pos is None:
                            ai_think_timer = None
                            ai_steps = []
                            player_turn = True
                        else:
                            i,j = pos
                            if matched[i][j] is None and not revealed[i][j]:
                                revealed[i][j] = True
                                img_id, _ = grid[i][j]
                                memory.setdefault(img_id, []).append((i,j))
                                flip_buffer.append((i,j))
                            else:
                                remaining = [(ii,jj) for ii in range(n) for jj in range(n)
                                             if matched[ii][jj] is None and not revealed[ii][jj] and (ii,jj) not in flip_buffer]
                                if remaining:
                                    alt = remaining[0]
                                    ii,jj = alt
                                    revealed[ii][jj] = True
                                    img_id, _ = grid[ii][jj]
                                    memory.setdefault(img_id, []).append((ii,jj))
                                    flip_buffer.append((ii,jj))
                                else:
                                    ai_steps = []
                                    ai_think_timer = None
                                    player_turn = True
                                    flip_buffer = []
                            ai_think_timer = pygame.time.get_ticks() + int(DELAY*1000)
                            if not ai_steps:
                                resolve_start = ai_think_timer

        # RESOLVE AI
        if resolve_start is not None and not player_turn and len(flip_buffer) >= 2:
            if pygame.time.get_ticks() >= resolve_start:
                (a,b), (c,d) = flip_buffer[0], flip_buffer[1]
                if grid[a][b][0] == grid[c][d][0]:
                    img_id = grid[a][b][0]
                    if img_id in memory:
                        del memory[img_id]
                    matched[a][b] = "AI"
                    matched[c][d] = "AI"
                    score_ai += 1

                    if last_failed_pair and frozenset({(a,b),(c,d)}) == last_failed_pair:
                        last_failed_pair = None
                else:
                    revealed[a][b] = False
                    revealed[c][d] = False
                    last_failed_pair = frozenset({(a,b),(c,d)})
                    img1 = grid[a][b][0]
                    img2 = grid[c][d][0]

                    if img1 in memory:
                        memory[img1] = [p for p in memory[img1] if p != (a,b)]
                        if len(memory[img1]) == 0:
                            del memory[img1]

                    if img2 in memory:
                        memory[img2] = [p for p in memory[img2] if p != (c,d)]
                        if len(memory[img2]) == 0:
                            del memory[img2]
                flip_buffer = []
                resolve_start = None
                player_turn = True
                ai_think_timer = None
                ai_steps = []

        # tick
        clock.tick(FPS)

# run
if __name__ == "__main__":
    main()
