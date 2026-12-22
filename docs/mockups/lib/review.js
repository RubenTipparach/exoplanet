// Everything the owner reviews: the mockups, the roadmap and the asset register. The one list: the tracker page draws it
// and tools/mockups/check.mjs writes mockup-work.md from it. Approvals live in the tracker's database, never here.
window.REVIEW = {
  survey: 'https://claude.ai/artifact/3DNSf7u88QZXXmP2LGnVq1',
  mockups: [
    { id: 'M1', title: 'Worlds', page: 'worlds.html', url: 'https://claude.ai/artifact/JWEngwZDVWKkyZpPxtivgo', change: 'worlds', img: 'shots/worlds.jpg', line: '87 planets, each with its measured size, star and light, and the class we gave it.', ask: 'Is this a list you would want to pick from?' },
    { id: 'M2', title: 'Terrain', page: 'terrain.html', url: 'https://claude.ai/artifact/VfbVmm71GREtKhJX3Guui8', change: 'terrain-generation', img: 'shots/terrain.jpg', line: 'Seeded maps in twelve planet classes, with curved shores and a color for each liquid.', ask: 'Do the shores, the palette and the liquids look right?' },
    { id: 'M3', title: 'Movement', page: 'movement.html', url: 'https://claude.ai/artifact/VZ1pYYPAzUD5hSCPDrfrJM', change: 'hex-movement', img: 'shots/movement.jpg', line: 'One unit to a hex: reach, long orders, sight, rivers, zones and a fight.', ask: 'Does moving and attacking feel right?' },
    { id: 'M4', title: 'City building', page: 'city.html', url: 'https://claude.ai/artifact/GyCXcEd5PJmUscZVnaGwjw', change: 'city-building', img: 'shots/city.jpg', line: 'Place districts on hexes. Streets and buildings grow by themselves.', ask: 'Is placing districts a real choice, and do the cities look good?' },
    { id: 'M5', title: 'Unit workshop', page: 'workshop.html', url: 'https://claude.ai/artifact/PCMfYEj4qns4UnVn26j68E', change: 'unit-workshop', img: 'shots/workshop.jpg', line: 'Mix 37 parts into a unit and see it built, with numbers for this planet.', ask: 'Do you want to keep swapping parts?' },
    { id: 'M6', title: 'Research', page: 'research.html', url: 'https://claude.ai/artifact/ASyCe7EiMRVsKoEfs2as26', change: 'research-tree', img: 'shots/research.jpg', line: '34 techs in five branches that open parts, districts and three endings.', ask: 'Can you see where you are going and why?' },
    { id: 'M7', title: 'Factions', page: 'factions.html', url: 'https://claude.ai/artifact/KKFmY5HfMtkVN3efGDSjAs', change: 'factions', img: 'shots/factions.jpg', line: 'Seven factions, each with a leader, one rule of its own and a way of building.', ask: 'Which would you play, and which would you cut?' },
    { id: 'M8', title: 'UI kit', page: 'ui-kit.html', url: 'https://claude.ai/artifact/39uWT7Sug7Wdd1mgiBkBD8', change: 'ui-kit', img: 'shots/ui-kit.jpg', line: 'The modeled and rendered panels, keys and dials every screen is made from.', ask: 'Does it feel like part of the world?' },
    { id: 'M9', title: 'Opening cutscene', page: '', url: '', change: 'cutscenes', img: '', line: 'Archive footage cut with our own renders. Listed, not drawn yet: the survey asks which footage.', ask: '' },
    { id: 'M10', title: 'Events and hazards', page: '', url: '', change: '', img: '', line: 'Each class has a hazard and the planet answers strain. Listed, not drawn yet.', ask: '' },
    { id: 'M11', title: 'A full turn', page: '', url: '', change: '', img: '', line: 'Map, city, workshop and research joined, against one rival. Drawn once M2 to M6 are approved.', ask: '' },
    { id: 'M12', title: 'Diplomacy', page: '', url: '', change: '', img: '', line: 'Talking to the seven leaders. Listed, not drawn yet.', ask: '' },
  ],
  roadmap: [
    { name: 'Mockups', state: 'now', line: 'M1 to M8 are drawn and playable. You check the look and the play of each one.' },
    { name: 'Second round of mockups', state: 'next', line: 'M9 to M12, and whatever your notes on the first eight ask for.' },
    { name: 'The gate', state: 'gate', line: 'No game code until every mockup is approved for the game and its assets are approved.' },
    { name: 'First playable', state: 'later', line: 'One planet, one faction, one rival: land, build, research, design units, move and fight.' },
    { name: 'Seven factions, twelve classes', state: 'later', line: 'Every doctrine playable, every hazard and event, all 87 worlds to choose from.' },
    { name: 'Endings and story', state: 'later', line: 'Accord, Ascent and Union, with cutscenes, music and sound.' },
  ],
  assets: [
    { id: 'A1', name: 'The seven leaders', img: 'shots/a-people.jpg', line: 'Our own sculpts, 14,000 to 18,000 triangles each.', source: 'tools/blender/build_colonists.py', license: 'Ours' },
    { id: 'A2', name: 'Unit parts', img: 'shots/a-parts.jpg', line: '37 parts: 6 chassis, power, tools, skins and fittings.', source: 'docs/mockups/lib/build3d.js, units3d.js', license: 'Ours' },
    { id: 'A3', name: 'UI pieces', img: 'shots/a-kit.jpg', line: 'Panels, plates, keys and the End turn button, rendered in Blender.', source: 'tools/blender/build_ui_kit.py', license: 'Ours' },
    { id: 'A4', name: 'Ground and liquids', img: 'shots/a-worlds.jpg', line: 'Twelve ground palettes and the colors of twelve liquids.', source: 'docs/mockups/lib/world3d.js, data/world_classes.json', license: 'Ours' },
    { id: 'A5', name: 'Native growth', img: 'shots/a-plants.jpg', line: 'Red fronds, bladders, caps, spires and the rest, by class.', source: 'docs/mockups/lib/world3d.js', license: 'Ours' },
    { id: 'A6', name: 'City buildings', img: 'shots/a-city.jpg', line: 'Seven ways to fill a plot, eleven districts and the arcology.', source: 'docs/mockups/lib/city3d.js', license: 'Ours' },
    { id: 'A7', name: 'Lettering', img: 'shots/a-type.jpg', line: 'B612, drawn for aircraft cockpits, with Saira Extra Condensed for titles.', source: 'Google Fonts', license: 'SIL Open Font License' },
  ],
};
