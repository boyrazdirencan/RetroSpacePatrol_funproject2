"""Simple retro-style space shooter inspired by classic arcade invaders.

Controls
--------
Left / Right arrows : Move the player ship
Space               : Fire laser (hold for auto-fire)
Esc or Q            : Quit

Dependencies: pygame>=2.0
Install via ``pip install pygame`` if missing.
"""

import math
import random
import sys
from array import array
from pathlib import Path

import pygame

# Ensure mixer is ready before pygame.init so sounds match retro sample rate
pygame.mixer.pre_init(22050, -16, 1, 256)

# Screen and gameplay constants
WIDTH, HEIGHT = 800, 600
FPS = 60
PLAYER_SPEED = 280
PLAYER_COOLDOWN = 0.35  # seconds between shots
BULLET_SPEED = 420
ALIEN_ROWS = 5
ALIEN_COLS = 10
ALIEN_STEP_X = 12
ALIEN_STEP_Y = 20
ALIEN_MOVE_INTERVAL = 0.55
ALIEN_PIXEL_SIZE = 2
ALIEN_ROW_GAP = 16
ALIEN_COLUMN_GAP = 12
ALIEN_BULLET_SPEED = 220
ALIEN_FIRE_BASE_DELAY = 1.6
ALIEN_FIRE_VARIANCE = 0.7
STAR_COUNT = 140

# Colors
BLACK = pygame.Color("black")
WHITE = pygame.Color("white")
PLAYER_COLOR = pygame.Color("#00C8FF")
PLAYER_THRUSTER = pygame.Color("#FF5555")
HUD_FOREGROUND = pygame.Color("#F2FF5A")
HUD_SHADOW = pygame.Color("#1B0033")
BULLET_COLOR = pygame.Color("#FFD966")
ALIEN_BULLET_COLOR = pygame.Color("#FF5A36")
STAR_COLORS = [pygame.Color("#FFFFFF"), pygame.Color("#C4F4FF"), pygame.Color("#FFE8AA")]

ALIEN_VARIANTS = [
    {
        "frames": [
            [
                "...XXXXXX...",
                "..XXXXXXXX..",
                ".XXXXXXXXXX.",
                "XXOOXXXXOOXX",
                "XXXXXXXXXXXX",
                "XXX.XX.XXXXX",
                "XX..XXXX..XX",
                ".XX......XX.",
                "..XX....XX..",
            ],
            [
                "...XXXXXX...",
                "..XXXXXXXX..",
                ".XXXXXXXXXX.",
                "XXOOXXXXOOXX",
                "XXXXXXXXXXXX",
                "XXXX....XXXX",
                ".XX.XXXX.XX.",
                "..XX....XX..",
                "...XXXXXX...",
            ],
        ],
        "color": pygame.Color("#7CFF4F"),
        "accent": pygame.Color("#F5FF9D"),
    },
    {
        "frames": [
            [
                "...XXXXXX...",
                "..XXXXXXXX..",
                ".XXOOXXOOXX.",
                "XXXXXXXXXXXX",
                "XX.XXXXXX.XX",
                "XXX.XXXX.XXX",
                ".XX......XX.",
                "..XX....XX..",
                "...XX..XX...",
            ],
            [
                "...XXXXXX...",
                "..XXXXXXXX..",
                ".XXOOXXOOXX.",
                "XXXXXXXXXXXX",
                "XXX.XXXX.XXX",
                ".XX.XXXX.XX.",
                "..XX....XX..",
                "...XXXXXX...",
                "..XX....XX..",
            ],
        ],
        "color": pygame.Color("#FF6FF9"),
        "accent": pygame.Color("#FFFFFF"),
    },
    {
        "frames": [
            [
                "...XXXXXX...",
                "..XOOOOOOX..",
                ".XXOXXXXOXX.",
                "XXOOXXXXOOXX",
                "XXXXXXXXXXXX",
                ".XX.XXXX.XX.",
                "..XX....XX..",
                "...X....X...",
                "...XX..XX...",
            ],
            [
                "...XXXXXX...",
                "..XOOOOOOX..",
                ".XXOXXXXOXX.",
                "XXOOXXXXOOXX",
                "XXXXXXXXXXXX",
                "..XXXXXX..X.",
                "...XX..XX...",
                "....XXXX....",
                "...X....X...",
            ],
        ],
        "color": pygame.Color("#66CCFF"),
        "accent": pygame.Color("#FFE5A1"),
    },
]

ALIEN_WIDTH = len(ALIEN_VARIANTS[0]["frames"][0][0]) * ALIEN_PIXEL_SIZE
ALIEN_HEIGHT = len(ALIEN_VARIANTS[0]["frames"][0]) * ALIEN_PIXEL_SIZE


def build_sprite(pattern_lines, body_color, accent_color):
    """Convert ASCII art pattern into a pygame Surface."""

    surface = pygame.Surface(
        (len(pattern_lines[0]) * ALIEN_PIXEL_SIZE, len(pattern_lines) * ALIEN_PIXEL_SIZE),
        pygame.SRCALPHA,
    )
    for y, row in enumerate(pattern_lines):
        for x, char in enumerate(row):
            if char == "X":
                surface.fill(
                    body_color,
                    (x * ALIEN_PIXEL_SIZE, y * ALIEN_PIXEL_SIZE, ALIEN_PIXEL_SIZE, ALIEN_PIXEL_SIZE),
                )
            elif char == "O":
                surface.fill(
                    accent_color,
                    (x * ALIEN_PIXEL_SIZE, y * ALIEN_PIXEL_SIZE, ALIEN_PIXEL_SIZE, ALIEN_PIXEL_SIZE),
                )
    return surface


def generate_square_wave(frequency, duration, volume=0.5):
    """Create a short retro square-wave sound without external assets."""

    if not pygame.mixer.get_init():
        return None

    sample_rate, _, _ = pygame.mixer.get_init()
    n_samples = max(1, int(duration * sample_rate))
    amplitude = int((2 ** 15 - 1) * max(0.0, min(volume, 1.0)))

    samples = array("h")
    for i in range(n_samples):
        t = i / sample_rate
        sample = amplitude if math.sin(2 * math.pi * frequency * t) >= 0 else -amplitude
        samples.append(sample)

    try:
        return pygame.mixer.Sound(buffer=samples.tobytes())
    except pygame.error:
        return None


class Star:
    def __init__(self):
        self.reset()

    def reset(self):
        self.x = random.uniform(0, WIDTH)
        self.y = random.uniform(0, HEIGHT)
        self.speed = random.uniform(40, 150)
        self.radius = random.choice([1, 2])
        self.color = random.choice(STAR_COLORS)
        self.flicker = random.uniform(0.6, 1.0)

    def update(self, dt):
        self.y += self.speed * dt
        self.flicker += random.uniform(-0.08, 0.08)
        self.flicker = max(0.4, min(1.0, self.flicker))
        if self.y > HEIGHT:
            self.reset()
            self.y = -5

    def draw(self, surface):
        color = self.color.lerp(BLACK, 1 - self.flicker)
        pygame.draw.circle(surface, color, (int(self.x), int(self.y)), self.radius)


class Bullet(pygame.sprite.Sprite):
    def __init__(self, pos):
        super().__init__()
        self.image = pygame.Surface((4, 14))
        self.image.fill(BULLET_COLOR)
        self.rect = self.image.get_rect(center=pos)

    def update(self, dt):
        self.rect.y -= int(BULLET_SPEED * dt)
        if self.rect.bottom < 0:
            self.kill()


class AlienBolt(pygame.sprite.Sprite):
    def __init__(self, pos, speed=None, trajectory=None):
        super().__init__()
        self.image = pygame.Surface((4, 16))
        self.image.fill(ALIEN_BULLET_COLOR)
        self.rect = self.image.get_rect(midtop=pos)
        # Set bullet speed based on level
        if speed is None:
            # Default speed is the original constant
            self.speed = ALIEN_BULLET_SPEED
        else:
            self.speed = speed
            
        # Set trajectory for diagonal movement (None for straight down)
        if trajectory is None:
            self.dx = 0  # No horizontal movement
            self.dy = self.speed  # Only vertical movement
        else:
            self.dx = trajectory[0]  # Horizontal component
            self.dy = trajectory[1]  # Vertical component

    def update(self, dt):
        self.rect.x += int(self.dx * dt)
        self.rect.y += int(self.dy * dt)
        if self.rect.top > HEIGHT or self.rect.right < 0 or self.rect.left > WIDTH:
            self.kill()


class Alien(pygame.sprite.Sprite):
    def __init__(self, pos, variant_index):
        super().__init__()
        variant = ALIEN_VARIANTS[variant_index % len(ALIEN_VARIANTS)]
        self.frames = [
            build_sprite(frame, variant["color"], variant["accent"])
            for frame in variant["frames"]
        ]
        self.frame_index = 0
        self.image = self.frames[self.frame_index]
        self.rect = self.image.get_rect(topleft=pos)

    def toggle_frame(self):
        self.frame_index = (self.frame_index + 1) % len(self.frames)
        self.image = self.frames[self.frame_index]


class Player(pygame.sprite.Sprite):
    WIDTH = 50
    HEIGHT = 28

    def __init__(self, pos):
        super().__init__()
        self.image = pygame.Surface((self.WIDTH, self.HEIGHT), pygame.SRCALPHA)
        pygame.draw.polygon(
            self.image,
            PLAYER_COLOR,
            [(0, self.HEIGHT), (self.WIDTH // 2, 0), (self.WIDTH, self.HEIGHT)],
        )
        pygame.draw.rect(
            self.image,
            PLAYER_THRUSTER,
            (self.WIDTH // 2 - 4, self.HEIGHT - 10, 8, 10),
        )
        self.rect = self.image.get_rect(center=pos)
        self.cooldown_timer = 0.0
        self.invincible = False  # Flag to track if player is invincible after being hit
        self.invincible_timer = 0.0  # Timer for invincibility duration

    def update(self, dt, pressed):
        dx = 0
        if pressed[pygame.K_LEFT] or pressed[pygame.K_a]:
            dx -= PLAYER_SPEED * dt
        if pressed[pygame.K_RIGHT] or pressed[pygame.K_d]:
            dx += PLAYER_SPEED * dt
        self.rect.x += int(dx)
        self.rect.x = max(24, min(WIDTH - 24 - self.rect.width, self.rect.x))
        if self.cooldown_timer > 0:
            self.cooldown_timer -= dt
            
        # Handle invincibility timer
        if self.invincible:
            self.invincible_timer -= dt
            if self.invincible_timer <= 0:
                self.invincible = False

    def can_shoot(self):
        return self.cooldown_timer <= 0

    def shoot(self, bullet_group):
        bullet_group.add(Bullet(self.rect.midtop))
        self.cooldown_timer = PLAYER_COOLDOWN


class AlienFleet:
    def __init__(self, group):
        self.group = group
        self.direction = 1
        self.timer = 0.0
        self.step_interval = ALIEN_MOVE_INTERVAL

    def update(self, dt):
        self.timer += dt
        if self.timer < self.step_interval:
            return
        self.timer = 0
        move_x = ALIEN_STEP_X * self.direction
        move_y = 0

        min_x, max_x = WIDTH, 0
        for alien in self.group.sprites():
            min_x = min(min_x, alien.rect.left)
            max_x = max(max_x, alien.rect.right)
        if (min_x + move_x < 30) or (max_x + move_x > WIDTH - 30):
            self.direction *= -1
            move_x = ALIEN_STEP_X * self.direction
            move_y = ALIEN_STEP_Y

        for alien in self.group.sprites():
            alien.rect.x += move_x
            alien.rect.y += move_y
            alien.toggle_frame()

    def reached_bottom(self):
        return any(alien.rect.bottom >= HEIGHT - 110 for alien in self.group.sprites())


class Game:
    def __init__(self):
        pygame.init()
        if not pygame.mixer.get_init():
            try:
                pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=256)
            except pygame.error:
                pass
        if pygame.mixer.get_init():
            pygame.mixer.set_num_channels(16)

        pygame.display.set_caption("Retro Space Patrol")
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("Courier", 24, bold=True)
        self.title_font = pygame.font.SysFont("Courier", 48, bold=True)
        self.menu_font = pygame.font.SysFont("Courier", 32, bold=True)
        
        # Menu states
        self.menu_state = "main"  # 'main', 'instructions', 'playing', 'game_over'
        
        # Initialize game components
        self._init_game_components()

    def _init_game_components(self):
        self.player = Player((WIDTH // 2, HEIGHT - 60))
        self.player_group = pygame.sprite.GroupSingle(self.player)
        self.bullets = pygame.sprite.Group()
        self.alien_bullets = pygame.sprite.Group()
        self.aliens = pygame.sprite.Group()
        self.stars = [Star() for _ in range(STAR_COUNT)]
        self.fleet = AlienFleet(self.aliens)
        self.score = 0
        self.lives = 3  # Player starts with 3 lives
        self.level = 1  # Start at level 1
        self.final_level_threshold = 10  # Level at which the enhanced victory animation plays
        self.game_over = False
        self.game_over_reason = None

        self.sfx = self._load_sfx()

        self._spawn_aliens()
        self._schedule_alien_fire()

    def _load_sfx(self):
        sounds = {}
        shoot = generate_square_wave(940, 0.11, 0.35)
        hit = generate_square_wave(300, 0.16, 0.45)
        lose = generate_square_wave(160, 0.4, 0.5)
        victory = generate_square_wave(760, 0.35, 0.4)
        alien_shot = generate_square_wave(520, 0.14, 0.28)
        for key, sound in (
            ("shoot", shoot),
            ("hit", hit),
            ("lose", lose),
            ("victory", victory),
            ("alien_shot", alien_shot),
        ):
            if sound is not None:
                sounds[key] = sound
        return sounds

    def _play_sfx(self, key):
        sound = self.sfx.get(key)
        if sound and pygame.mixer.get_init():
            sound.play()

    def _spawn_aliens(self):
        formation_width = ALIEN_COLS * ALIEN_WIDTH + (ALIEN_COLS - 1) * ALIEN_COLUMN_GAP
        start_x = (WIDTH - formation_width) // 2
        start_y = 80
        for row in range(ALIEN_ROWS):
            variant_index = row % len(ALIEN_VARIANTS)
            for col in range(ALIEN_COLS):
                x = start_x + col * (ALIEN_WIDTH + ALIEN_COLUMN_GAP)
                y = start_y + row * (ALIEN_HEIGHT + ALIEN_ROW_GAP)
                self.aliens.add(Alien((x, y), variant_index))

    def _schedule_alien_fire(self):
        # Make aliens fire more frequently as the level increases
        # Calculate base delay based on level (decrease delay as level increases)
        base_delay = max(0.4, ALIEN_FIRE_BASE_DELAY * (0.9 ** self.level))
        variance = ALIEN_FIRE_VARIANCE * (0.9 ** self.level)  # Also decrease variance
        base = max(0.4, base_delay - variance)
        self.alien_fire_timer = random.uniform(base, base_delay + variance)

    def _select_shooting_alien(self):
        if not self.aliens:
            return None
        columns = {}
        for alien in self.aliens:
            key = round(alien.rect.centerx / max(1, ALIEN_WIDTH + ALIEN_COLUMN_GAP))
            if key not in columns or alien.rect.y > columns[key].rect.y:
                columns[key] = alien
        return random.choice(list(columns.values())) if columns else None

    def _next_level(self):
        """Advance to the next level and spawn more aliens"""
        # Show a temporary victory scene before proceeding to the next level
        self._show_victory_intermission()
        
        self.level += 1
        # Clear any remaining bullets
        self.bullets.empty()
        self.alien_bullets.empty()
        # Reset player position
        self.player.rect.centerx = WIDTH // 2
        self.player.rect.bottom = HEIGHT - 60
        # Spawn new wave of aliens for the next level
        self._spawn_aliens()
        # Increase fleet movement speed based on level (faster movement as level increases)
        # But ensure it doesn't go below a reasonable minimum
        self.fleet.step_interval = max(0.15, ALIEN_MOVE_INTERVAL * (0.85 ** self.level))
        # Reset invincibility if active
        self.player.invincible = False
        self.player.invincible_timer = 0.0

    def _show_victory_intermission(self):
        """Show a temporary victory scene for a few seconds"""
        # If this is a high enough level, show the special victory animation
        if self.level >= self.final_level_threshold:
            self._show_final_victory_animation()
        else:
            # Draw the game state with a victory message
            # This will be shown for 3 seconds before continuing
            start_time = pygame.time.get_ticks()
            duration = 3000  # 3 seconds
            
            while pygame.time.get_ticks() - start_time < duration:
                dt = self.clock.tick(FPS) / 1000.0
                # Handle events during the intermission
                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        pygame.quit()
                        sys.exit()
                    if event.type == pygame.KEYDOWN:
                        if event.key in (pygame.K_ESCAPE, pygame.K_q):
                            pygame.quit()
                            sys.exit()
                
                # Draw the game state with victory message overlay
                self.screen.fill(BLACK)
                for star in self.stars:
                    star.update(dt)
                    star.draw(self.screen)
                
                # Draw game elements
                if not self.player.invincible or int(pygame.time.get_ticks() / 150) % 2 == 0:
                    self.player_group.draw(self.screen)
                self.bullets.draw(self.screen)
                self.alien_bullets.draw(self.screen)
                # Note: Aliens are already empty at this point
                
                # Draw UI elements
                score_text = self.font.render(f"SCORE < {self.score:05d} >", True, HUD_FOREGROUND)
                shadow = self.font.render(f"SCORE < {self.score:05d} >", True, HUD_SHADOW)
                self.screen.blit(shadow, (22, 22))
                self.screen.blit(score_text, (20, 20))
                
                lives_text = self.font.render(f"LIVES: {self.lives}", True, HUD_FOREGROUND)
                lives_shadow = self.font.render(f"LIVES: {self.lives}", True, HUD_SHADOW)
                self.screen.blit(lives_shadow, (WIDTH - 202, 22))
                self.screen.blit(lives_text, (WIDTH - 200, 20))
                
                level_text = self.font.render(f"LEVEL: {self.level}", True, HUD_FOREGROUND)
                level_shadow = self.font.render(f"LEVEL: {self.level}", True, HUD_SHADOW)
                self.screen.blit(level_shadow, (WIDTH - 122, 52))
                self.screen.blit(level_text, (WIDTH - 120, 50))

                # Draw victory message in the center
                victory_msg = self.title_font.render("VICTORY!", True, HUD_FOREGROUND)
                victory_shadow = self.title_font.render("VICTORY!", True, HUD_SHADOW)
                msg_rect = victory_msg.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 40))
                shadow_rect = victory_shadow.get_rect(center=(WIDTH // 2 + 3, HEIGHT // 2 - 40 + 3))
                self.screen.blit(victory_shadow, shadow_rect)
                self.screen.blit(victory_msg, msg_rect)
                
                # Draw "ADVANCING TO LEVEL X" message
                next_level_msg = self.font.render(f"ADVANCING TO LEVEL {self.level + 1}", True, HUD_FOREGROUND)
                next_level_shadow = self.font.render(f"ADVANCING TO LEVEL {self.level + 1}", True, HUD_SHADOW)
                next_rect = next_level_msg.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 20))
                next_shadow_rect = next_level_shadow.get_rect(center=(WIDTH // 2 + 2, HEIGHT // 2 + 20 + 2))
                self.screen.blit(next_level_shadow, next_shadow_rect)
                self.screen.blit(next_level_msg, next_rect)
                
                # Draw progress indicator
                elapsed = pygame.time.get_ticks() - start_time
                progress = min(1.0, elapsed / duration)
                bar_width = 300
                bar_height = 10
                bar_x = WIDTH // 2 - bar_width // 2
                bar_y = HEIGHT // 2 + 60
                
                pygame.draw.rect(self.screen, HUD_SHADOW, (bar_x, bar_y, bar_width, bar_height), 1)
                pygame.draw.rect(self.screen, HUD_FOREGROUND, (bar_x, bar_y, int(bar_width * progress), bar_height))
                
                # Play victory sound once at the beginning of the intermission
                if elapsed < 100 and not hasattr(self, '_victory_played'):
                    self._play_sfx("victory")
                    self._victory_played = True
                
                pygame.display.flip()
            
            # Clean up flag after intermission
            if hasattr(self, '_victory_played'):
                delattr(self, '_victory_played')

    def _show_final_victory_animation(self):
        """Show the special final victory animation with growing text and screen shake"""
        # This would integrate the victory animation script
        # For this implementation, I'll create a simplified version in pygame
        import time as time_module
        
        # Store original screen to restore later
        original_screen = self.screen.copy()
        
        # Animation variables
        start_time = pygame.time.get_ticks()
        animation_duration = 4000  # 4 seconds
        
        # Play enhanced victory sound
        self._play_final_victory_sfx()
        
        # Generate particles
        particles = []
        for _ in range(150):
            angle = random.uniform(0, 2 * math.pi)
            speed = random.uniform(50, 200)
            life = random.uniform(1.0, 3.0)
            
            particles.append({
                'x': WIDTH // 2,
                'y': HEIGHT // 2,
                'dx': math.cos(angle) * speed,
                'dy': math.sin(angle) * speed,
                'size': random.uniform(2, 8),
                'life': life,
                'max_life': life,
                'color': random.choice([HUD_FOREGROUND, pygame.Color("red"), pygame.Color("yellow"), pygame.Color("orange")])
            })
        
        # Animation loop
        while pygame.time.get_ticks() - start_time < animation_duration:
            dt = self.clock.tick(FPS) / 1000.0
            elapsed = (pygame.time.get_ticks() - start_time) / 1000.0
            
            # Handle events
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    return
                if event.type == pygame.KEYDOWN:
                    if event.key in (pygame.K_ESCAPE, pygame.K_q):
                        return
            
            # Calculate animation values
            # Growing text effect
            base_size = 80
            growth_factor = 0.5 + min(2.0, (elapsed * 1.5) ** 1.5)  # Rapid growth
            current_size = int(base_size * growth_factor)
            
            # Screen shake effect (more intense)
            shake_intensity = 0
            if elapsed < 2.0:  # Strong shake for first 2 seconds
                shake_intensity = 20 * (2.0 - elapsed) / 2.0  # Decreasing
            else:
                shake_intensity = 5 * abs(math.sin(elapsed * 35))  # Continuing oscillation
            
            # Calculate shake offset
            shake_angle = elapsed * 50  # Rotate shake direction over time
            shake_offset_x = math.sin(shake_angle) * shake_intensity
            shake_offset_y = math.cos(shake_angle * 1.2) * shake_intensity
            
            # Update particles
            for p in particles[:]:
                p['x'] += p['dx'] * dt
                p['y'] += p['dy'] * dt
                p['dy'] += 100 * dt  # Gravity
                p['life'] -= dt
                
                if p['life'] <= 0:
                    particles.remove(p)
            
            # Draw everything with shake effect
            self.screen.fill(BLACK)
            
            # Draw particles
            for p in particles:
                alpha = min(255, int(255 * (p['life'] / p['max_life'])))
                size = max(1, int(p['size'] * (p['life'] / p['max_life'])))
                
                # Create a surface for the particle with alpha
                s = pygame.Surface((size*2, size*2), pygame.SRCALPHA)
                pygame.draw.circle(s, (*p['color'].rgb, alpha), (size, size), size)
                self.screen.blit(s, (p['x'] - size + shake_offset_x, p['y'] - size + shake_offset_y))
            
            # Draw "VICTORY" text with growing and shaking effect
            font = pygame.font.SysFont("Courier", current_size, bold=True)
            
            # Draw shadow with multiple offsets for a more dramatic effect
            victory_shadow = font.render("VICTORY", True, HUD_SHADOW)
            for offset in [(5, 5), (7, 7), (3, 3)]:
                shadow_rect = victory_shadow.get_rect(center=(WIDTH//2 + offset[0] + shake_offset_x, 
                                                              HEIGHT//2 + offset[1] + shake_offset_y))
                self.screen.blit(victory_shadow, shadow_rect)
            
            # Draw main text
            victory_text = font.render("VICTORY", True, HUD_FOREGROUND)
            text_rect = victory_text.get_rect(center=(WIDTH//2 + shake_offset_x, HEIGHT//2 + shake_offset_y))
            self.screen.blit(victory_text, text_rect)
            
            # Draw pulsating border around text
            border_size = current_size // 2
            pygame.draw.rect(self.screen, HUD_FOREGROUND, 
                            (WIDTH//2 - border_size + shake_offset_x, HEIGHT//2 - border_size//2 + shake_offset_y, 
                             border_size * 2, border_size), 2)
            
            pygame.display.flip()
        
        # Small delay after animation to let effects settle
        pygame.time.delay(500)

    def _play_final_victory_sfx(self):
        """Play an enhanced Atari-style victory music"""
        try:
            import math
            from array import array
            
            if not pygame.mixer.get_init():
                return
                
            sample_rate = 22050
            duration = 4.0  # seconds
            n_samples = int(duration * sample_rate)
            amplitude = int((2 ** 15 - 1) * 0.8)  # 80% volume
            
            samples = array("h")
            
            # Create an Atari-style victory sequence: 
            # A melody with arpeggiated chords and chiptune-style effects
            note_sequence = [
                (523.25, 0.4),  # C5
                (659.25, 0.4),  # E5
                (783.99, 0.4),  # G5
                (1046.50, 0.8), # C6
                (783.99, 0.3),  # G5
                (659.25, 0.3),  # E5
                (523.25, 1.0),  # C5 - longer hold
            ]
            
            # Generate the music sequence
            current_time = 0
            for note_freq, note_duration in note_sequence:
                note_samples = int(note_duration * sample_rate)
                note_start_idx = len(samples)
                
                for i in range(note_samples):
                    t = (i / sample_rate) + current_time
                    # Classic square wave for Atari feel
                    wave_value = 1.0 if math.sin(2 * math.pi * note_freq * t) >= 0 else -1.0
                    
                    # Add a simple harmonic to make it less harsh
                    harmonic_freq = note_freq * 2
                    harmonic_value = 0.3 * (1.0 if math.sin(2 * math.pi * harmonic_freq * t) >= 0 else -1.0)
                    
                    # Combine fundamentals and harmonics
                    final_wave = (wave_value + harmonic_value) * 0.5
                    
                    # Apply envelope (simple attack and decay)
                    envelope = 1.0
                    attack_time = 0.05  # 50ms attack
                    decay_time = note_duration - 0.1  # decay for most of the note
                    if i < attack_time * sample_rate:
                        envelope = i / (attack_time * sample_rate)  # Attack
                    elif i > (note_duration - decay_time) * sample_rate:
                        time_since_decay_start = i - (note_duration - decay_time) * sample_rate
                        envelope = 1.0 - (time_since_decay_start / (decay_time * sample_rate))  # Decay
                    
                    sample_val = int(final_wave * amplitude * envelope)
                    samples.append(sample_val)
                
                current_time += note_duration
            
            # Add a little chiptune flourish at the end
            flourish_duration = 0.5
            flourish_start = len(samples)
            flourish_samples = int(flourish_duration * sample_rate)
            
            for i in range(flourish_samples):
                t = i / sample_rate
                # Upward arpeggio flourish
                freq = 523.25 + (t * 400)  # Sweep up in frequency
                wave_value = 1.0 if math.sin(2 * math.pi * freq * t) >= 0 else -1.0
                final_wave = wave_value * (1.0 - (t / flourish_duration))  # Fade out
                sample_val = int(final_wave * amplitude * 0.7)
                samples.append(sample_val)
            
            # Play the generated music
            sound = pygame.mixer.Sound(buffer=samples.tobytes())
            sound.play()
        except:
            # Fallback to original sound if generation fails
            self._play_sfx("victory")

    def _spawn_aliens(self):
        """Spawn aliens for the current level with increasing difficulty"""
        # Calculate number of rows and columns based on the level
        # Add more aliens as levels increase, but cap at reasonable numbers
        rows = min(ALIEN_ROWS + (self.level - 1), 7)  # Cap at 7 rows
        cols = min(ALIEN_COLS + (self.level - 1) * 2, 15)  # Cap at 15 columns
        
        # Clear any existing aliens
        self.aliens.empty()
        
        formation_width = cols * ALIEN_WIDTH + (cols - 1) * ALIEN_COLUMN_GAP
        start_x = (WIDTH - formation_width) // 2
        start_y = 80 - (self.level - 1) * 5  # Move formation up slightly on higher levels for more space
        
        for row in range(rows):
            variant_index = row % len(ALIEN_VARIANTS)
            for col in range(cols):
                x = start_x + col * (ALIEN_WIDTH + ALIEN_COLUMN_GAP)
                y = start_y + row * (ALIEN_HEIGHT + ALIEN_ROW_GAP)
                self.aliens.add(Alien((x, y), variant_index))
        
        # Update the fleet reference to the new aliens group
        self.fleet = AlienFleet(self.aliens)

    def _alien_fire(self):
        shooter = self._select_shooting_alien()
        if not shooter:
            return
        # Calculate bullet speed based on current level
        bullet_speed = ALIEN_BULLET_SPEED * (1.1 ** self.level)
        
        # Determine if we should fire diagonally (level 3 and above)
        if self.level >= 3:
            # Select a random direction for diagonal firing (-1 for left, 0 for straight, 1 for right)
            direction = random.choice([-1, 0, 1])
            
            # Calculate trajectory components for diagonal movement
            # The total speed should remain consistent, so use trigonometry
            angle = 0.5  # How diagonal the shot is (0 = straight, higher = more diagonal)
            dx = direction * bullet_speed * angle
            dy = bullet_speed * (1 - angle * 0.3)  # Slightly reduced vertical speed to keep total speed reasonable
            
            bolt = AlienBolt(shooter.rect.midbottom, speed=bullet_speed, trajectory=(dx, dy))
        else:
            # For level 1-2, fire straight down
            bolt = AlienBolt(shooter.rect.midbottom, speed=bullet_speed)
        
        self.alien_bullets.add(bolt)
        self._play_sfx("alien_shot")

    def run(self):
        while True:
            dt = self.clock.tick(FPS) / 1000.0
            self._handle_events(dt)
            if self.menu_state == "playing" and not self.game_over:
                self._update(dt)
            self._draw()

    def _handle_events(self, dt):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_ESCAPE, pygame.K_q):
                    if self.menu_state == "main" or self.menu_state == "instructions":
                        pygame.quit()
                        sys.exit()
                    elif self.menu_state == "playing" or self.menu_state == "game_over":
                        self.menu_state = "main"
                        self._init_game_components()  # Reset game if coming from playing state
                if self.menu_state == "main":
                    if event.key == pygame.K_RETURN or event.key == pygame.K_SPACE:
                        self.menu_state = "playing"
                    elif event.key == pygame.K_i:  # Instructions
                        self.menu_state = "instructions"
                    elif event.key == pygame.K_ESCAPE:  # Exit
                        pygame.quit()
                        sys.exit()
                elif self.menu_state == "instructions":
                    if event.key == pygame.K_RETURN or event.key == pygame.K_SPACE or event.key == pygame.K_ESCAPE:
                        self.menu_state = "main"
                elif self.menu_state == "game_over":
                    if event.key == pygame.K_r:  # Restart game
                        self.menu_state = "playing"
                        self._init_game_components()  # Reset to fresh game state

        keys = pygame.key.get_pressed()
        if self.menu_state == "playing":
            if self.game_over:
                if keys[pygame.K_r]:
                    self.menu_state = "playing"
                    self._init_game_components()
                elif keys[pygame.K_ESCAPE]:  # Go back to main menu
                    self.menu_state = "main"
                    self._init_game_components()
                return

            self.player.update(dt, keys)
            if keys[pygame.K_SPACE] and self.player.can_shoot():
                self.player.shoot(self.bullets)
                self._play_sfx("shoot")

    def _set_game_over(self, reason):
        if self.game_over:
            return
        self.game_over = True
        self.game_over_reason = reason
        if reason == "win":
            self._play_sfx("victory")
        else:
            self._play_sfx("lose")
        # The game over screen will be handled by the draw method

    def _update(self, dt):
        for star in self.stars:
            star.update(dt)

        self.bullets.update(dt)
        self.alien_bullets.update(dt)
        self.fleet.update(dt)

        self.alien_fire_timer -= dt
        if self.alien_fire_timer <= 0 and not self.game_over:
            self._alien_fire()
            self._schedule_alien_fire()

        hits = pygame.sprite.groupcollide(self.aliens, self.bullets, True, True)
        if hits:
            self.score += len(hits) * 10
            self._play_sfx("hit")
            remaining = len(self.aliens)
            if remaining:
                ratio = remaining / (ALIEN_ROWS * ALIEN_COLS)
                self.fleet.step_interval = max(0.15, ALIEN_MOVE_INTERVAL * ratio)

        # Check for collisions only if player is not invincible
        if not self.player.invincible:
            if self.fleet.reached_bottom() or pygame.sprite.spritecollideany(self.player, self.aliens):
                self.lives -= 1
                if self.lives <= 0:
                    self._set_game_over("lose")
                else:
                    # Make player invincible for a short time after being hit
                    self.player.invincible = True
                    self.player.invincible_timer = 2.0  # 2 seconds of invincibility
                    # Reset player position after losing a life
                    self.player.rect.centerx = WIDTH // 2
                    self.player.rect.bottom = HEIGHT - 60
                    # Clear any remaining alien bullets
                    self.alien_bullets.empty()

            if pygame.sprite.spritecollide(self.player, self.alien_bullets, True):
                self.lives -= 1
                if self.lives <= 0:
                    self._set_game_over("lose")
                else:
                    # Make player invincible for a short time after being hit
                    self.player.invincible = True
                    self.player.invincible_timer = 2.0  # 2 seconds of invincibility
                    # Reset player position after losing a life
                    self.player.rect.centerx = WIDTH // 2
                    self.player.rect.bottom = HEIGHT - 60
                    # Clear any remaining alien bullets
                    self.alien_bullets.empty()

        if not self.aliens:
            self._next_level()

    def _draw(self):
        # Draw stars in background regardless of menu state
        self.screen.fill(BLACK)
        for star in self.stars:
            star.draw(self.screen)

        if self.menu_state == "main":
            self._draw_main_menu()
        elif self.menu_state == "instructions":
            self._draw_instructions()
        elif self.menu_state == "playing":
            self._draw_gameplay()
        elif self.menu_state == "game_over":
            self._draw_game_over()
            
        pygame.display.flip()

    def _draw_main_menu(self):
        # Draw retro-style borders and decorations
        self._draw_retro_decorations()
        
        # Draw title with retro styling
        title_text = self.title_font.render("RETRO SPACE PATROL", True, HUD_FOREGROUND)
        title_shadow = self.title_font.render("RETRO SPACE PATROL", True, HUD_SHADOW)
        title_rect = title_text.get_rect(center=(WIDTH // 2, HEIGHT // 4))
        shadow_rect = title_shadow.get_rect(center=(WIDTH // 2 + 3, HEIGHT // 4 + 3))
        self.screen.blit(title_shadow, shadow_rect)
        self.screen.blit(title_text, title_rect)
        
        # Draw retro-style title underline
        underline_start = (WIDTH // 2 - title_rect.width // 2, HEIGHT // 4 + title_rect.height + 5)
        underline_end = (WIDTH // 2 + title_rect.width // 2, HEIGHT // 4 + title_rect.height + 5)
        pygame.draw.line(self.screen, HUD_FOREGROUND, underline_start, underline_end, 2)
        
        # Draw menu options with retro styling
        menu_y = HEIGHT // 2
        options = [
            "PRESS ENTER OR SPACE TO START",
            "PRESS 'I' FOR INSTRUCTIONS", 
            "PRESS ESC TO QUIT"
        ]
        
        for i, option in enumerate(options):
            text = self.menu_font.render(option, True, HUD_FOREGROUND)
            shadow = self.menu_font.render(option, True, HUD_SHADOW)
            text_rect = text.get_rect(center=(WIDTH // 2, menu_y + i * 50))
            shadow_rect = shadow.get_rect(center=(WIDTH // 2 + 2, menu_y + i * 50 + 2))
            self.screen.blit(shadow, shadow_rect)
            self.screen.blit(text, text_rect)
            
            # Draw selection indicators
            if i == 0:  # Start option
                self._draw_retro_arrow(WIDTH // 2 - text_rect.width // 2 - 20, menu_y + i * 50)
            elif i == 1:  # Instructions option
                self._draw_retro_arrow(WIDTH // 2 - text_rect.width // 2 - 20, menu_y + i * 50)
            elif i == 2:  # Quit option
                self._draw_retro_arrow(WIDTH // 2 - text_rect.width // 2 - 20, menu_y + i * 50)

    def _draw_retro_decorations(self):
        """Draw retro-style sci-fi decorations around the screen edges"""
        # Corner decorations - pixel art style
        self._draw_retro_corner(20, 20)  # Top-left
        self._draw_retro_corner(WIDTH - 40, 20)  # Top-right
        self._draw_retro_corner(20, HEIGHT - 40)  # Bottom-left
        self._draw_retro_corner(WIDTH - 40, HEIGHT - 40)  # Bottom-right
        
        # Side decorations
        for i in range(0, WIDTH, 80):
            if i > 100 and i < WIDTH - 100:  # Don't draw over title area
                self._draw_retro_star(i, 10, 3)
                self._draw_retro_star(i, HEIGHT - 20, 3)
        
        # Floating pixel art elements
        self._draw_retro_ufo(100, HEIGHT // 3)
        self._draw_retro_ufo(WIDTH - 100, HEIGHT // 3 + 50)
        self._draw_retro_ship(50, HEIGHT // 2 + 50)
        self._draw_retro_ship(WIDTH - 50, HEIGHT // 2)

    def _draw_retro_corner(self, x, y):
        """Draw a retro-style corner decoration"""
        # Pixel art style corner with grid pattern
        for i in range(4):
            for j in range(4):
                if (i + j) % 2 == 0:  # Checkerboard pattern
                    pygame.draw.rect(self.screen, HUD_FOREGROUND, (x + i * 4, y + j * 4, 3, 3))
        
        # Add a small pixel art alien
        pygame.draw.rect(self.screen, pygame.Color("green"), (x + 12, y + 2, 8, 8))  # Body
        pygame.draw.rect(self.screen, pygame.Color("red"), (x + 14, y, 2, 2))  # Left eye
        pygame.draw.rect(self.screen, pygame.Color("red"), (x + 18, y, 2, 2))  # Right eye

    def _draw_retro_star(self, x, y, size):
        """Draw a pixel art star"""
        color = random.choice(STAR_COLORS)
        pygame.draw.circle(self.screen, color, (x, y), size)
        # Add glow effect
        for i in range(1, 3):
            pygame.draw.circle(self.screen, color.lerp(BLACK, 0.7), (x, y), size + i, 1)

    def _draw_retro_ufo(self, x, y):
        """Draw a pixel art UFO"""
        # UFO body
        pygame.draw.ellipse(self.screen, pygame.Color("#7CFF4F"), (x - 15, y - 5, 30, 10))
        # UFO cockpit
        pygame.draw.ellipse(self.screen, pygame.Color("#F5FF9D"), (x - 10, y - 8, 20, 6))
        # Pulsing light
        pulse = int(2 + 1 * abs(math.sin(pygame.time.get_ticks() / 200)))
        pygame.draw.circle(self.screen, pygame.Color("yellow"), (x, y + 5), pulse)

    def _draw_retro_ship(self, x, y):
        """Draw a pixel art spaceship"""
        # Ship body
        points = [(x, y - 10), (x - 8, y + 8), (x + 8, y + 8)]
        pygame.draw.polygon(self.screen, PLAYER_COLOR, points)
        # Thruster
        pygame.draw.rect(self.screen, PLAYER_THRUSTER, (x - 3, y + 8, 6, 8))
        # Pulsing engine glow
        pulse = int(3 + 1 * abs(math.sin(pygame.time.get_ticks() / 150)))
        pygame.draw.circle(self.screen, pygame.Color("orange"), (x, y + 16), pulse)

    def _draw_retro_arrow(self, x, y):
        """Draw a retro-style arrow for menu selection"""
        arrow_points = [(x, y + 10), (x + 10, y + 5), (x, y)]
        pygame.draw.polygon(self.screen, pygame.Color("yellow"), arrow_points)

    def _draw_instructions(self):
        # Draw retro-style borders and decorations
        self._draw_retro_decorations()
        
        title_text = self.title_font.render("INSTRUCTIONS", True, HUD_FOREGROUND)
        title_shadow = self.title_font.render("INSTRUCTIONS", True, HUD_SHADOW)
        title_rect = title_text.get_rect(center=(WIDTH // 2, HEIGHT // 6))
        shadow_rect = title_shadow.get_rect(center=(WIDTH // 2 + 3, HEIGHT // 6 + 3))
        self.screen.blit(title_shadow, shadow_rect)
        self.screen.blit(title_text, title_rect)
        
        # Draw retro-style title underline
        underline_start = (WIDTH // 2 - title_rect.width // 2, HEIGHT // 6 + title_rect.height + 5)
        underline_end = (WIDTH // 2 + title_rect.width // 2, HEIGHT // 6 + title_rect.height + 5)
        pygame.draw.line(self.screen, HUD_FOREGROUND, underline_start, underline_end, 2)
        
        # Draw instructions text
        instructions = [
            "CONTROLS:",
            "LEFT / RIGHT ARROWS : Move the player ship",
            "SPACE               : Fire laser (hold for auto-fire)",
            "ESC or Q            : Quit or return to menu",
            "",
            "OBJECTIVE:",
            "Destroy all alien invaders before they reach the bottom!",
            "",
            "PRESS ENTER, SPACE, OR ESC TO RETURN TO MAIN MENU"
        ]
        
        start_y = HEIGHT // 4
        for i, line in enumerate(instructions):
            text = self.font.render(line, True, HUD_FOREGROUND)
            shadow = self.font.render(line, True, HUD_SHADOW)
            text_rect = text.get_rect(center=(WIDTH // 2, start_y + i * 30))
            shadow_rect = shadow.get_rect(center=(WIDTH // 2 + 2, start_y + i * 30 + 2))
            self.screen.blit(shadow, shadow_rect)
            self.screen.blit(text, text_rect)

    def _draw_gameplay(self):
        # Draw game elements during gameplay
        # Draw player with blinking effect if invincible
        if self.player.invincible:
            # Blink the player every 0.15 seconds when invincible
            blink_interval = 0.15
            time_passed = pygame.time.get_ticks() / 1000.0
            if int(time_passed / blink_interval) % 2 == 0:
                self.player_group.draw(self.screen)
        else:
            self.player_group.draw(self.screen)
        
        self.bullets.draw(self.screen)
        self.alien_bullets.draw(self.screen)
        self.aliens.draw(self.screen)

        # Draw score with retro styling
        score_text = self.font.render(f"SCORE < {self.score:05d} >", True, HUD_FOREGROUND)
        shadow = self.font.render(f"SCORE < {self.score:05d} >", True, HUD_SHADOW)
        self.screen.blit(shadow, (22, 22))
        self.screen.blit(score_text, (20, 20))
        
        # Draw lives with retro styling
        lives_text = self.font.render(f"LIVES: {self.lives}", True, HUD_FOREGROUND)
        lives_shadow = self.font.render(f"LIVES: {self.lives}", True, HUD_SHADOW)
        self.screen.blit(lives_shadow, (WIDTH - 202, 22))
        self.screen.blit(lives_text, (WIDTH - 200, 20))
        
        # Draw level with retro styling
        level_text = self.font.render(f"LEVEL: {self.level}", True, HUD_FOREGROUND)
        level_shadow = self.font.render(f"LEVEL: {self.level}", True, HUD_SHADOW)
        self.screen.blit(level_shadow, (WIDTH - 122, 52))
        self.screen.blit(level_text, (WIDTH - 120, 50))
        
        # Draw small corner decorations during gameplay for consistency
        pygame.draw.rect(self.screen, HUD_FOREGROUND, (15, 15, 6, 6), 1)
        pygame.draw.rect(self.screen, HUD_FOREGROUND, (WIDTH - 21, 15, 6, 6), 1)
        pygame.draw.rect(self.screen, HUD_FOREGROUND, (15, HEIGHT - 21, 6, 6), 1)
        pygame.draw.rect(self.screen, HUD_FOREGROUND, (WIDTH - 21, HEIGHT - 21, 6, 6), 1)

        if self.game_over:
            self.menu_state = "game_over"

    def _draw_game_over(self):
        # Draw game elements in background
        self.player_group.draw(self.screen)
        self.bullets.draw(self.screen)
        self.alien_bullets.draw(self.screen)
        self.aliens.draw(self.screen)

        # Draw score
        score_text = self.font.render(f"SCORE < {self.score:05d} >", True, HUD_FOREGROUND)
        shadow = self.font.render(f"SCORE < {self.score:05d} >", True, HUD_SHADOW)
        self.screen.blit(shadow, (22, 22))
        self.screen.blit(score_text, (20, 20))

        # Draw lives on game over screen
        lives_text = self.font.render(f"LIVES: {self.lives}", True, HUD_FOREGROUND)
        lives_shadow = self.font.render(f"LIVES: {self.lives}", True, HUD_SHADOW)
        self.screen.blit(lives_shadow, (WIDTH - 202, 22))
        self.screen.blit(lives_text, (WIDTH - 200, 20))
        
        # Draw level on game over screen
        level_text = self.font.render(f"LEVEL: {self.level}", True, HUD_FOREGROUND)
        level_shadow = self.font.render(f"LEVEL: {self.level}", True, HUD_SHADOW)
        self.screen.blit(level_shadow, (WIDTH - 122, 52))
        self.screen.blit(level_text, (WIDTH - 120, 50))

        # Draw retro-style borders and decorations (but fewer for game over)
        # Corner decorations
        self._draw_retro_corner_small(20, 20)
        self._draw_retro_corner_small(WIDTH - 40, 20)
        self._draw_retro_corner_small(20, HEIGHT - 40)
        self._draw_retro_corner_small(WIDTH - 40, HEIGHT - 40)

        # Draw game over message
        if self.game_over_reason == "win":
            msg = "VICTORY! PRESS R TO PLAY AGAIN"
            msg2 = "OR ESC TO RETURN TO MAIN MENU"
        else:
            msg = "GAME OVER! PRESS R TO TRY AGAIN"
            msg2 = "OR ESC TO RETURN TO MAIN MENU"
        
        text = self.font.render(msg, True, HUD_FOREGROUND)
        text2 = self.font.render(msg2, True, HUD_FOREGROUND)
        shadow = self.font.render(msg, True, HUD_SHADOW)
        shadow2 = self.font.render(msg2, True, HUD_SHADOW)
        
        msg_rect = text.get_rect(center=(WIDTH // 2, HEIGHT // 2))
        msg2_rect = text2.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 40))
        shadow_rect = shadow.get_rect(center=(WIDTH // 2 + 2, HEIGHT // 2 + 2))
        shadow2_rect = shadow2.get_rect(center=(WIDTH // 2 + 2, HEIGHT // 2 + 42))
        
        self.screen.blit(shadow, shadow_rect)
        self.screen.blit(shadow2, shadow2_rect)
        self.screen.blit(text, msg_rect)
        self.screen.blit(text2, msg2_rect)
        
        # Draw victory or defeat animation based on game outcome
        if self.game_over_reason == "win":
            self._draw_retro_explosion(WIDTH // 2, HEIGHT // 3, pygame.Color("yellow"))
        else:
            self._draw_retro_explosion(WIDTH // 2, HEIGHT // 3, pygame.Color("red"))

    def _draw_retro_corner_small(self, x, y):
        """Draw a smaller retro-style corner decoration for game over screen"""
        # Simple pixel art corner
        pygame.draw.rect(self.screen, HUD_FOREGROUND, (x, y, 3, 3))
        pygame.draw.rect(self.screen, HUD_FOREGROUND, (x + 5, y, 3, 3))
        pygame.draw.rect(self.screen, HUD_FOREGROUND, (x, y + 5, 3, 3))
        pygame.draw.rect(self.screen, HUD_FOREGROUND, (x + 5, y + 5, 3, 3))
        
        # Small pixel art element
        pygame.draw.rect(self.screen, pygame.Color("blue"), (x + 2, y + 2, 4, 4))

    def _draw_retro_explosion(self, x, y, color):
        """Draw a retro-style explosion animation for win/lose"""
        # Pulsing circle animation
        pulse = int(10 + 5 * abs(math.sin(pygame.time.get_ticks() / 100)))
        pygame.draw.circle(self.screen, color, (x, y), pulse, 2)
        # Add some particles
        for i in range(5):
            angle = (pygame.time.get_ticks() / 50 + i * 72) % 360
            dist = int(15 + 5 * abs(math.sin(pygame.time.get_ticks() / 200)))
            px = x + int(dist * math.cos(math.radians(angle)))
            py = y + int(dist * math.sin(math.radians(angle)))
            pygame.draw.circle(self.screen, color, (px, py), 2)


def main():
    script_dir = Path(__file__).resolve().parent
    if script_dir != Path.cwd():
        script_dir_str = str(script_dir)
        if script_dir_str not in sys.path:
            sys.path.append(script_dir_str)
    Game().run()


if __name__ == "__main__":
    main()
