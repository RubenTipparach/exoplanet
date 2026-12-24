// Everything the owner reviews: the mockups, the roadmap and the asset register. The one list: the tracker page draws it
// and tools/mockups/check.mjs writes mockup-work.md from it. Approvals live in the tracker's database, never here.
window.REVIEW = {
  survey: 'https://claude.ai/artifact/3DNSf7u88QZXXmP2LGnVq1',
  mockups: [
    { id: 'M1', title: 'Worlds', page: 'worlds.html', url: 'https://claude.ai/artifact/JWEngwZDVWKkyZpPxtivgo', change: 'worlds', img: 'shots/worlds.jpg', line: '87 planets, each with its measured size, star and light, and the class we gave it.', ask: 'Is this a list you would want to pick from?' },
    { id: 'M2', title: 'Terrain', page: 'terrain.html', url: 'https://claude.ai/artifact/VfbVmm71GREtKhJX3Guui8', change: 'terrain-generation', img: 'shots/terrain.jpg', line: 'Seeded maps in twelve planet classes, with curved shores and a color for each liquid.', ask: 'Do the shores, the palette and the liquids look right?' },
    { id: 'M3', title: 'Movement', page: 'movement.html', url: 'https://claude.ai/artifact/VZ1pYYPAzUD5hSCPDrfrJM', change: 'hex-movement', img: 'shots/movement.jpg', line: 'Plan a move, then confirm it or end the turn. Units can sleep, guard and explore. Sight, rivers, zones and a fight.', ask: 'Does planning, confirming and canceling feel right?' },
    { id: 'M4', title: 'City building', page: 'city.html', url: 'https://claude.ai/artifact/GyCXcEd5PJmUscZVnaGwjw', change: 'city-building', img: 'shots/city.jpg', line: 'Place districts on hexes. Streets and buildings grow by themselves.', ask: 'Is placing districts a real choice, and do the cities look good?' },
    { id: 'M5', title: 'Units', page: 'units.html', url: 'https://claude.ai/artifact/PCMfYEj4qns4UnVn26j68E', change: 'unit-rosters', img: 'shots/units.jpg', line: '56 units, all redrawn, in three ages. See Its ages.', ask: 'Can you tell whose unit it is, and from which age, at a glance? Which would you redo?' },
    { id: 'M6', title: 'Research', page: 'research.html', url: 'https://claude.ai/artifact/ASyCe7EiMRVsKoEfs2as26', change: 'research-tree', img: 'shots/research.jpg', line: '34 techs in five branches, each with its turns and a picture of what it opens: units, districts and bonuses. The game uses this same tree.', ask: 'Can you see where you are going and why?' },
    { id: 'M7', title: 'Factions', page: 'factions.html', url: 'https://claude.ai/artifact/KKFmY5HfMtkVN3efGDSjAs', change: 'factions', img: 'shots/factions.jpg', line: 'Seven factions, each with a live leader in a place of their own, a doctrine and a roster.', ask: 'Which would you play, and which would you cut?' },
    { id: 'M8', title: 'Interface', page: 'ui-kit.html', url: 'https://claude.ai/artifact/39uWT7Sug7Wdd1mgiBkBD8', change: 'ui-kit', img: 'shots/ui-kit.jpg', line: 'The game screen and the council vote, in seven sets of dark machined hardware.', ask: 'Can you find what you need, does each set feel like its people, and is the council a scene you want to play?' },
    { id: 'M9', title: 'Opening cutscene', page: '', url: '', change: 'cutscenes', img: '', line: 'Archive footage cut with our own renders. Listed, not drawn yet: the survey asks which footage.', ask: '' },
    { id: 'M10', title: 'Events and hazards', page: '', url: '', change: '', img: '', line: 'Each class has a hazard and the planet answers strain. Listed, not drawn yet.', ask: '' },
    { id: 'M11', title: 'The playable game', page: 'play.html', url: 'https://claude.ai/artifact/WZz3u5Z9MUMFcU2QWQ3F8A', change: 'full-turn', img: 'shots/play.jpg', line: 'Land, found cities, research, explore, fight and win against up to eleven others, with raiders and free cities, on any of the 87 planets. Build ships and mine the system.', ask: 'Is it fun for fifty turns? Where did you wait, get lost, or stop caring?' },
    { id: 'M12', title: 'Diplomacy', page: '', url: '', change: '', img: '', line: 'Talking to the seven leaders. Listed, not drawn yet.', ask: '' },
    { id: 'M13', title: 'Fight', page: 'fight.html', url: 'https://claude.ai/artifact/R4RyoYkuqPznJYg7i53Xsj', change: 'fights', img: 'shots/fight.jpg', line: 'See the odds, tap again, and watch the fight on the map. Every armed unit has its own weapon. Slow, Skip, Again and Close up.', ask: 'Does a fight feel good to watch, and is the forecast clear? Which weapon would you redo?' },
    { id: 'M14', title: 'Playtests', page: 'playtests.html', url: 'https://claude.ai/artifact/YD1mir2MJ38f13bgxT4bkW', change: 'full-turn', img: 'shots/playtests.jpg', line: 'Ten whole games played by Claude, each with a film and a log of every turn, and what was broken, unfair, dull or confusing.', ask: 'Which of these should be fixed first? Do the films show what you want to see?' },
  ],
  roadmap: [
    { name: 'Mockups', state: 'now', line: 'M1 to M8, M11 and M13 are drawn. M11 is a whole game to play. You check the look and the play of each one.' },
    { name: 'Second round of mockups', state: 'next', line: 'M9, M10 and M12, and whatever your notes on the first ten ask for.' },
    { name: 'The gate', state: 'gate', line: 'No game code until every mockup is approved for the game and its assets are approved.' },
    { name: 'First playable', state: 'later', line: 'The playable mockup, rebuilt in TypeScript, with online rooms.' },
    { name: 'Seven factions, twelve classes', state: 'later', line: 'Every doctrine playable, every hazard and event, all 87 worlds to choose from.' },
    { name: 'Endings and story', state: 'later', line: 'One ending for each faction, with cutscenes, music and sound.' },
  ],
  assets: [
    { id: 'A1', name: 'The seven leaders', img: 'shots/a-people.jpg', line: 'Our own sculpts, rigged and live. Set 1, with new heads: sculpted after Renaissance portraits, on a face built in loops.', source: 'tools/blender/build_leaders.py, build_leaders_2.py, face_mesh.py, rig_leaders.py', license: 'Ours' },
    { id: 'A2', name: 'The 56 units', img: 'shots/a-units.jpg', line: 'Seven rosters of eight, redrawn in three ages of make. The seven Line units exist in each age.', source: 'docs/mockups/lib/units3d.js, rosters3d.js', license: 'Ours' },
    { id: 'A3', name: 'UI pieces', img: 'shots/a-kit.jpg', line: 'Eight sets of frames, keys and dials, rendered in Blender.', source: 'tools/blender/build_ui_kit.py', license: 'Ours' },
    { id: 'A4', name: 'Ground and liquids', img: 'shots/a-worlds.jpg', line: 'Twelve ground palettes and the colors of twelve liquids.', source: 'docs/mockups/lib/world3d.js, data/world_classes.json', license: 'Ours' },
    { id: 'A5', name: 'Native growth', img: 'shots/a-plants.jpg', line: 'Red fronds, bladders, caps, spires and the rest, by class.', source: 'docs/mockups/lib/world3d.js', license: 'Ours' },
    { id: 'A6', name: 'City buildings', img: 'shots/a-city.jpg', line: 'Seven ways to fill a plot, eleven districts and the arcology.', source: 'docs/mockups/lib/city3d.js', license: 'Ours' },
    { id: 'A8', name: 'Weapons and blasts', img: 'shots/a-fight.jpg', line: 'Eleven ways of striking: mauls, rams, melt, rails, tracers, thorns, light, sound, rockets, grapples and torpedoes, with smoke, sparks and burns.', source: 'docs/mockups/lib/fight3d.js, data/combat.json', license: 'Ours' },
    { id: 'A7', name: 'Lettering', img: 'shots/a-type.jpg', line: 'B612, drawn for aircraft cockpits, with Saira Extra Condensed for titles.', source: 'Google Fonts', license: 'SIL Open Font License' },
  ],
};
