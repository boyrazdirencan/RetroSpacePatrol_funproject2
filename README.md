# Retro Space Patrol

A fun and practice project for learning game development with Python and Pygame. This is a retro-style space shooter inspired by classic arcade invaders with modern enhancements.

## Features

- Classic space shooter gameplay with modern enhancements
- 3 lives system for extended gameplay
- Progressive level system with increasing difficulty
- Visual effects including screen shake and particle explosions
- Authentic Atari-style victory music
- Diagonal alien firing mechanics from level 3+
- Dynamic enemy formations that change with each level
- Configurable final level threshold with enhanced victory animation

## Game Mechanics

- **Controls**: Left/Right arrows to move, Space to shoot
- **Lives**: Start with 3 lives, lose one when hit by aliens or their bullets
- **Level Progression**: Advance to increasingly challenging levels after clearing all aliens
- **Difficulty Scaling**: More enemies, faster movement, frequent alien firing, and diagonal shots as levels progress
- **Victory Animations**: Special animations when completing levels, enhanced for "final" levels (level 10 by default)

## Installation

1. Make sure you have Python 3 installed
2. Install pygame: `pip install pygame`
3. Run the game: `python 1.py`

## Files

- `1.py` - Main game file with all functionality
- `icon.png` - Game icon
- `requirements.txt` - Python dependencies
- `run_game.py` - Convenience script to launch the game
- `.gitignore` - Git ignore file
- `RetroSpacePatrol.app` - macOS application bundle to run the game directly
- `RunRetroSpacePatrol.app` - macOS application bundle to run via launch script
- `launch_retro_game.command` - macOS command script with game icon

## How to Play

1. Launch the game with any of these methods:
   - Direct: `python 1.py`
   - Via launch script: `python run_game.py`
   - Via command script: `./launch_retro_game.command`
   - Via app bundle: Double-click `RetroSpacePatrol.app`
2. Use arrow keys to move your ship left and right
3. Press space to shoot lasers at the alien invaders
4. Destroy all aliens to advance to the next level
5. Avoid alien bullets and prevent aliens from reaching the bottom
6. Complete as many levels as possible before losing all lives

## macOS Shortcuts with Custom Icons

This repository includes multiple ways to run the game with custom icons:

- `RetroSpacePatrol.app` - A macOS application bundle with the custom icon that runs the game directly
- `RunRetroSpacePatrol.app` - A macOS application bundle with the custom icon that runs the game via the launch script
- `launch_retro_game.command` - A command script with the custom icon applied
- `run_game.py` - The Python launch script with the custom icon applied

All executable files have the custom game icon applied and will display with the game icon in Finder.

## Development Notes

This project was created as a practice exercise to learn game development concepts including:
- Pygame framework usage
- Game state management
- Collision detection
- Animation systems
- Audio generation
- Progressive difficulty curves

## License

This is a practice project, feel free to use and modify as needed.

1. Create a new file called `launch_game.command` with the following content:
```bash
#!/bin/bash
cd "$(dirname "$0")"
python 1.py
```

2. Make it executable: `chmod +x launch_game.command`

3. To apply the icon:
   - Copy the icon.png file
   - Select launch_game.command in Finder
   - Press Cmd+I (Get Info)
   - Click on the icon in the top-left corner of the info window
   - Press Cmd+V (Paste)
   - Close the info window

## Development Notes

This project was created as a practice exercise to learn game development concepts including:
- Pygame framework usage
- Game state management
- Collision detection
- Animation systems
- Audio generation
- Progressive difficulty curves

## License

This is a practice project, feel free to use and modify as needed.