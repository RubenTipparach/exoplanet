// The research tree as the player sees it, one drawing for the game (play.html) and its mockup (research.html): a column an
// era, a lane a branch, and on every tech its emblem, the turns it takes and a picture of each thing it opens.
(function () {
  'use strict';
  const { el, icon } = UI, NS = 'http://www.w3.org/2000/svg', D = EXO_DATA, defs = D.districts.districts, LAST = D.game.last_turn;
  // One emblem a tech, solid, 24 x 24.
  const dot = (x, y, r) => `M${x - r} ${y}a${r} ${r} 0 1 0 ${2 * r} 0a${r} ${r} 0 1 0 ${-2 * r} 0z`, xy = (a, r, x = 12, y = 12) => `${(x + r * Math.cos(a)).toFixed(2)} ${(y + r * Math.sin(a)).toFixed(2)}`, ring = (n, f) => Array.from({ length: n }, (_, i) => f(i * 2 * Math.PI / n - Math.PI / 2)).join('');
  const ART = {
    native_culture: 'M3 14h18c0 5-4 8-9 8s-9-3-9-8zM11 13V8C7 8 5 6 5 2c4 0 7 2 7 5 0-2 2-4 6-4 0 4-2 6-5 6v4z', field_ecology: 'M4 20C2 9 9 3 21 3c1 12-6 18-14 16L5 22zM7 17 17 7l-1-1L6 16z',
    chirality_diet: 'M11 2v20C5 20 2 16 2 12S5 4 11 2zM8 8v8c-2-1-3-2-3-4s1-3 3-4zM13 2c6 2 9 6 9 10s-3 8-9 10z', living_materials: 'M2 13h9v4H2zM13 13h9v4h-9zM2 18.500h5v3.500H2zM9 18.500h8v3.500H9zM19 18.500h3v3.500h-3zM12 11C7 11 5 8 5 3c5 0 7 2 7 5 0-3 2-5 7-6 0 6-2 9-7 9z',
    biome_design: dot(12, 12, 11) + dot(12, 12, 9) + 'M4 14c3-3 5-3 8 0s5 3 8 0c-1 4-4 6-8 6s-7-2-8-6zM11 5h2v7h-2zM8 6.500c0 2 1 3 3 3v-1.500c-1 0-1.500-.5-3-1.500zM16 6.500c0 2-1 3-3 3v-1.500c1 0 1.500-.5 3-1.500z', closed_biosphere: 'M2 19a10 14 0 0 1 20 0zM4.500 17h15a7.500 10 0 0 0-15 0zM11 16.500v-3c-3 0-4-2-4-4 3 0 5 1 5 3 0-2 2-3 5-3 0 2-1 4-4 4v3zM1 20.500h22v2H1z',
    planet_dialogue: dot(8, 15.5, 6.5) + 'M11 5.500A10 10 0 0 1 18 12.500h-2.500A7.500 7.500 0 0 0 11 8zM12 1a14 14 0 0 1 10.500 11.500H20A11.500 11.500 0 0 0 12 3.500z', regolith_works: 'M1 16h10v6H1zM13 16h10v6H13zM7 8.500h10v6H7zM12 1l3.500 5.500h-7z',
    sealed_hulls: 'M1 12h22l-4 9.500H5zM12 14.500a2 2 0 1 0 0 4 2 2 0 0 0 0-4zM6 3h12v7.500H6zM9 5v3h6V5z', sintered_ground: 'M9 2h6l6 20H3zM11.200 4v3h1.600V4zM11 10v4h2v-4zM10.700 17v4h2.600v-4z', pressure_vessels: 'M7 3h10a5 9 0 0 1 0 18H7A5 9 0 0 1 7 3zM8 6v12h8V6z' + dot(12, 12, 3),
    deep_foundry: 'M3 2h14v3l5 1-1 3-4-1v2c0 3-3 5-7 5s-7-2-7-5zM9 16.500h2v3h6v3H3v-3h6z', arcology_frames: 'M11 1h2l7 21h-3.200l-1.300-4h-7L7.200 22H4zM12 6l-1.500 4.500h3zM9.800 12.800l-1 3h6.400l-1-3z', woven_metals: 'M2 3h9v4.500H2zM13 3h9v4.500h-9zM2 9.750h4v4.500H2zM8 9.750h8v4.500H8zM18 9.750h4v4.500h-4zM2 16.500h9V21H2zM13 16.500h9V21h-9z',
    sky_tether: 'M11 5.500h2V10h2v3h-2v4.500h-2V13H9v-3h2zM6 1h12v4H6zM4 18h16l2 4.500H2z', red_light_film: dot(12, 7, 5) + 'M2 14h20l-2 3H4zM4.500 19h15l-2 3h-11z', cryo_chemistry: ring(6, (a) => `M${xy(a - 0.12, 2.6)}L${xy(a - 0.09, 11)} ${xy(a + 0.09, 11)} ${xy(a + 0.12, 2.6)}zM${xy(a, 5.5)}L${xy(a - 0.42, 9.2)} ${xy(a - 0.24, 9.8)} ${xy(a, 8)} ${xy(a + 0.24, 9.8)} ${xy(a + 0.42, 9.2)}z`),
    isotope_harvest: dot(12, 12, 2.4) + ring(3, (a) => `M${xy(a - 0.52, 4.4)}L${xy(a - 0.52, 11)}A11 11 0 0 1 ${xy(a + 0.52, 11)}L${xy(a + 0.52, 4.4)}A4.4 4.4 0 0 0 ${xy(a - 0.52, 4.4)}z`), thick_air_flight: 'M1 10c7-4.500 15-4.500 22 0l-9 2.500V18l3.500 3h-11l3.500-3v-5.500z', small_reactors: 'M6 22V9l2-6h8l2 6v13zM9 11v3.500h6V11zM9 16.500V20h6v-3.500z',
    rail_acceleration: 'M1 8h14V4.500l8 7.500-8 7.500V16H1zM4 10.500v3h3v-3zM9 10.500v3h3v-3z', coherent_light: 'M12 3l2.200 6.800L21 12l-6.800 2.200L12 21l-2.200-6.800L3 12l6.800-2.200zM0 11h2v2H0zM22 11h2v2h-2zM11 0h2v2h-2zM11 22h2v2h-2z', pocket_fusion: 'M12 3.500c6 0 11 3.700 11 8.500s-5 8.500-11 8.500S1 16.800 1 12s5-8.500 11-8.500zM12 7.500c-4 0-7 2-7 4.500s3 4.500 7 4.500 7-2 7-4.500-3-4.500-7-4.500z' + dot(12, 12, 2.4),
    gait_control: 'M8 1h8v5l-3.500 5L18 17v2.500h3V23h-9v-4.500L7 11l3-5H8z', open_ledger: 'M1 4c4-1 8-1 10 1v16c-2-2-6-2-10-1zM23 4c-4-1-8-1-10 1v16c2-2 6-2 10-1zM3.500 8v1.700h5V8zM15.500 8v1.700h5V8zM3.500 12v1.700h5V12zM15.500 12v1.700h5V12z',
    machine_judgement: 'M4.500 4.500h15v15h-15zM12 8c-2.500 0-4.200 2-5.200 4 1 2 2.700 4 5.200 4s4.200-2 5.200-4c-1-2-2.700-4-5.200-4z' + dot(12, 12, 2) + 'M7 1h2v2.500H7zM11 1h2v2.500h-2zM15 1h2v2.500h-2zM7 20.500h2V23H7zM11 20.500h2V23h-2zM15 20.500h2V23h-2zM1 7h2.500v2H1zM1 11h2.500v2H1zM1 15h2.500v2H1zM20.500 7H23v2h-2.500zM20.500 11H23v2h-2.500zM20.500 15H23v2h-2.500z', swarm_logic: [[12, 5], [5.5, 10], [18.5, 10], [12, 13], [5.5, 19], [18.5, 19]].map(([x, y]) => `M${x} ${y - 4}l3.600 6.500-3.600-1.700-3.600 1.700z`).join(''),
    linked_minds: dot(6, 8, 4) + dot(18, 8, 4) + 'M1 21c0-5 2-7.500 5-7.500s5 2.500 5 7.500zM13 21c0-5 2-7.500 5-7.500s5 2.500 5 7.500zM10.500 7h3v2h-3z', common_law: 'M11 2h2v3h8v2h-1l3 7c0 2-2 3-4 3s-4-1-4-3l3-7h-5v12h4v3H7v-3h4V7H6l3 7c0 2-2 3-4 3s-4-1-4-3l3-7H3V5h8zM5 9l-2 5h4zM19 9l-2 5h4z', one_question: ring(9, (a) => dot(+xy(a, 10).split(' ')[0], +xy(a, 10).split(' ')[1], 1.6)) + 'M8.300 10a3.700 3.700 0 1 1 5.200 3.400c-.4.200-.5.400-.5.800V15h-2.200v-1c0-1.200.7-1.900 1.600-2.300a1.600 1.600 0 1 0-2-1.700zM10.700 16.200h2.400v2.300h-2.400z',
    strata_reading: [0, 6, 12].map((y) => `M1 ${y + 6}c5-4 8 2 13 0 3-1 6-2 9 0v3.700c-4-2-6 0-9 1-5 2-9-4-13 0z`).join(''), shard_grammar: ring(9, (a) => `M${xy(a - 0.24, 6)}L${xy(a - 0.12, 11.4)} ${xy(a + 0.2, 10)} ${xy(a + 0.2, 6)}z`), deep_song: 'M1.500 10h2.700v4H1.500zM5.700 7h2.700v10H5.700zM9.900 2h2.700v20H9.900zM14.100 6h2.700v12h-2.700zM18.300 9.500H21v5h-2.700z', first_grammar: 'M5 1h11l4 5-2 17H4L2 8zM8 6.500v2h7v-2zM7.500 11v2H13v-2zM7 15.500v2h8v-2z',
    soil_making: 'M2 13h20v3c-3-1.500-5 1.500-8 .5s-5-1.500-7 0-3 .5-5 0zM2 18.500c3 1 4-1 7 0s6 1 13-.5v4H2zM11 12V8C7.500 8 6 6 6 3c3 0 5.500 1.500 5.500 4 0-3 2.500-5 6.500-5 0 4-2 6-5 6v4z',
    wild_medicine: 'M9 1h6v6h6v6h-6v3H9v-3H3V7h6zM12 23c-5 0-8-2-9-5 4-1 8 0 9 3 1-3 5-4 9-3-1 3-4 5-9 5z',
    grown_shelter: 'M12 1c7 4 10 10 10 15v6h-6v-5a4 4 0 0 0-8 0v5H2v-6C2 11 5 5 12 1zM11 5v5h2V5zM6 10l1.500 3 1-1L7 9zM18 10l-1.500 3-1-1L17 9z',
    shared_growth: dot(6, 6, 4) + dot(18, 6, 4) + dot(12, 18, 4.500) + 'M6 11l4 4 1.500-1.500L8 10zM18 11l-4 4-1.500-1.500L16 10zM10.500 5h3v2h-3z',
    slow_weather: 'M6 12a4.500 4.500 0 0 1 .5-9A6 6 0 0 1 18 4.500a3.800 3.800 0 0 1 0 7.500zM2 14.500h15v2H2zM6 18h16v2H6zM3 21.500h9v2H3z',
    second_spring: ring(8, (a) => `M${xy(a - 0.3, 3.8)}Q${xy(a - 0.5, 8)} ${xy(a, 11.5)}Q${xy(a + 0.5, 8)} ${xy(a + 0.3, 3.8)}z`) + dot(12, 12, 2.600),
    shared_world: dot(12, 12, 11) + 'M12 3a9 9 0 0 0-8.500 6c3 1 4 3 7 2s2-5 1.500-8zM21 12c-3 0-6 1-6 4s1 4 1 4a9 9 0 0 0 5-8zM4 15a9 9 0 0 0 6 5.500c0-3-3-5-6-5.500z',
    quarry_lines: 'M1 6h22v3.500H1zM4 10.500h16V14H4zM7 15h10v3.500H7zM10 19.500h4V22h-4zM17 1l5 3.500h-9z',
    harbor_frames: 'M3 2h15l3 4h-4v12h-3V6H8v12H5V6H3zM10 8h3v5h-3zM1 19.500c3-1.500 5 1.500 8 0s5 1.500 7 0 4 0 7 0V23H1z',
    fitted_stone: 'M1 4h7l2 4-2 4H1zM10 4h13v4.500l-3 3.500h-9.500l1.500-4zM1 13.500h11l2 3-2 4.500H1zM14 13.500h9V21h-8.500l1.500-4.500z',
    fine_tooling: 'M2 3h7v5l3 3-2 2-3-3H2zM13 13l2-2 7 7a2 2 0 0 1-3 3zM15 2l2 2-4 4 3 3 4-4 2 2a6 6 0 0 1-8 5L6 22l-4-4 8-8a6 6 0 0 1 5-8z',
    cast_basalt: ring(6, (a) => `L${xy(a, 5.2, 12, 6.5)}`).replace('L', 'M') + 'z' + ring(6, (a) => `L${xy(a, 5.2, 6.2, 16.5)}`).replace('L', 'M') + 'z' + ring(6, (a) => `L${xy(a, 5.2, 17.8, 16.5)}`).replace('L', 'M') + 'z',
    light_frames: 'M12 1l11 20H1zM12 6.500L9.500 11h5zM8 13.500L5 18.700h5.500zM16 13.500l-2.500 5.200H19zM12 13.500l-2 4h4z',
    single_crystal: 'M12 1l5 7-5 15L7 8zM5.500 9l4 11L2 13zM18.500 9l-4 11 7.500-7zM12 4l-2.500 4h5z',
    world_works: ring(10, (a) => `M${xy(a - 0.16, 8)}L${xy(a - 0.12, 11.5)} ${xy(a + 0.12, 11.5)} ${xy(a + 0.16, 8)}z`) + dot(12, 12, 8.500) + dot(12, 12, 6) + 'M7 13c2-3 4 0 5-1s2-2 5-1c0 4-2 6-5 6s-5-2-5-4z',
    storage_beds: 'M2 3h20v4H2zM2 9h20v4H2zM2 15h20v4H2zM4 4.200v1.600h6V4.200zM4 10.200v1.600h10v-1.600zM4 16.200v1.600h15v-1.600zM5 20h3v2.500H5zM16 20h3v2.500h-3z',
    wind_lattice: [[7, 7], [17, 7], [12, 16]].map(([x, y]) => dot(x, y, 1.400) + [0, 1, 2].map((i) => { const a = i * 2.094 - 1.57; return `M${xy(a - 0.5, 1.8, x, y)}L${xy(a, 5.8, x, y)} ${xy(a + 0.5, 1.8, x, y)}z`; }).join('')).join('') + 'M11 19h2v4h-2z',
    heat_towers: 'M4 9h7l1 13H3zM14 9h6l1 13h-7zM6 1c3 2-1 3 1.500 6h-2C3 4 7 3 6 1zM16 1c3 2-1 3 1.500 6h-2C13 4 17 3 16 1zM5.500 12v2h4v-2zM15.500 12v2h3v-2z',
    beam_relay: 'M3 13a9 9 0 0 1 8-9v3a6 6 0 0 0-5 6zM5 14h7l3 8H2zM14 2l9 3-9 3zM10 9.500l12 5v2l-12-5z',
    cold_plasma: 'M12 2c6 0 9 4 9 10s-3 10-9 10S3 18 3 12 6 2 12 2zM12 5c-4 0-6 3-6 7s2 7 6 7 6-3 6-7-2-7-6-7zM13 7l-5 6h3.500L10 17.500l6-6.500h-3.500z',
    star_mirror: 'M3 3c9 3 9 15 0 18l-1-2c6-3 6-11 0-14zM15 4l1.500 5L22 10.500 16.500 12 15 17.500 13.500 12 9 10.500 13.500 9zM18 17h4v2h-4zM17 20h3v2h-3z',
    second_sun: dot(9, 14, 6) + dot(18, 6, 4) + 'M8 5h2v2.500H8zM0 13h2.500v2H0zM2 6l1.500-1.500L5.500 6.500 4 8zM8 20.500h2V23H8zM2 21.500L4 19.500 5.500 21l-2 2zM17.300 0h1.500v1.500h-1.500zM22.500 5.300H24v1.500h-1.500zM17 18l1.500-1.500 2 2L19 20z',
    common_maps: 'M1 4l7-2 8 2 7-2v18l-7 2-8-2-7 2zM8.200 4.500v13.300l1.300.3V4.800zM14.500 6v13.300l1.300.3V6.200zM3 9l3-1v2l-3 1zM18 12l3-1v2l-3 1z',
    fair_exchange: 'M1 7h13V3l8 5.500-8 5.500v-4H1zM23 14.500H10v-3l-8 5.500 8 5.500v-4h13z',
    teaching_engines: 'M12 2l11 5-11 5L1 7zM5 10.500l7 3.200 7-3.200V16c-2 2.500-5 3.500-7 3.500S7 18.500 5 16zM20.500 9H22v8h-1.500zM19.800 17.500h3v4h-3z',
    drill_schools: 'M12 1l4 4-4 4-4-4zM5 8l4 4-4 4-4-4zM19 8l4 4-4 4-4-4zM12 11l4 4-4 4-4-4zM3 20h18v2.500H3z',
    open_hours: dot(12, 12, 11) + dot(12, 12, 8.500) + 'M11 5h2v6.300l4.500 2.600-1 1.800L11 12.500z',
    long_memory: 'M12 2c6 0 10 4 10 10s-4 10-10 10S2 18 2 12h3c0 4 3 7 7 7s7-3 7-7-3-7-7-7c-3 0-5 2-5 5s2 4.500 4.500 4.500S15.500 13 15.500 11 14 8.500 12.500 8.500V6c3 0 5.500 2 5.500 5s-2.500 6-6 6-7.500-3-7.500-7S8 2 12 2z',
    quiet_mind: 'M12 2a7 7 0 0 1 7 7c0 3-1.500 4-2 6v2H8v-3H5l1-4a7 7 0 0 1 6-8zM8 18.500h9V22H8zM9 9.500c2 2 4 2 6 0l-1-1c-1.300 1.200-2.700 1.200-4 0z',
    careful_digging: 'M3 2h18v3H3zM11 5h2v8h4l-5 6-5-6h4zM1 15h5l3 5h6l3-5h5v7H1z',
    glyph_tables: 'M3 1h18v22H3zM6 4v4h3V4zM11 4v1.500h2.500V8H15V4zM17 4v4h1.500V4zM6 10v1.500h2V14h1.500v-4zM11.500 10v4h3v-4zM16.500 10l1 4 1-4zM6 16v4h1.500v-2.500H9V16zM11 18.500V20h4v-1.500zM17 16v4h1.500v-4z',
    old_roads: 'M9 1h6l7 22H2zM11.300 3v3.500h1.400V3zM11.100 9v4h1.800V9zM10.800 15.500V21h2.400v-5.500z',
    echo_mapping: 'M10.500 1h3v7h-3zM4 10.500c5-3 11-3 16 0l-1.300 1.800c-4-2.400-9.400-2.400-13.400 0zM6.500 14c3.500-2 7.500-2 11 0l-1.200 1.800c-2.800-1.500-5.800-1.500-8.600 0zM9 17.500c2-1 4-1 6 0L12 23z',
    warning_signs: 'M12 1l11.500 21H.5zM10.700 8l.5 7h1.600l.5-7zM10.700 16.500v2.500h2.600v-2.500z',
    builders_math: 'M2 22V2l20 20zM5.500 11v7.500H13zM14 2h2.500v3H20v2.500h-3.500V11H14V7.500h-3V5h3z',
    the_answer: dot(12, 12, 11) + ring(9, (a) => dot(+xy(a, 8.5).split(' ')[0], +xy(a, 8.5).split(' ')[1], 1.3)) + 'M6.800 12l2-2 2.500 2.500 4.500-5 2 1.900-6.500 7.100z',
  };
  UI.icons.goalstar = ['#ffc45a', ring(5, (a) => `L${xy(a, 11)} ${xy(a + Math.PI / 5, 4.8)}`).replace('L', 'M') + 'z'];
  /** Everything a tech opens for a faction: [{ pic or icon, short, name, line }]. A line unit is there from the start, so no tech opens it. */
  function opens(t, faction) {
    const end = D.game.endings[faction.id]; return [...D.units.units.filter((u) => u.tech === t.id && u.faction === faction.id && !['Line', 'Builder', 'Envoy'].includes(u.role)).map((u) => ({ pic: UNIT_PICS[u.id], name: u.name, line: `Unit. ${[u.attack ? `Attack ${u.attack}` : '', `defense ${u.defence}`, `moves ${u.moves}`].filter(Boolean).join(', ')}` })),
      ...defs.filter((d) => d.tech === t.id).map((d) => ({ ...(d.id === 'garden' ? { icon: 'native' } : { pic: DISTRICT_PICS[`${faction.id}-${d.id}`] }), name: d.name, line: 'District. ' + d.line })), ...(D.wonders ? D.wonders.wonders.filter((w) => w.tech === t.id).map((w) => ({ icon: w.icon, name: w.name, line: 'Wonder, one on the planet. ' + EXO.gainText(w.gives[0], defs).map((x) => x.text).join(', ') })) : []), ...(t.id === 'sealed_hulls' ? [{ icon: 'water', name: 'Cross liquid', line: 'Land units cross liquid, and cities build on shallow water' }] : []),
      ...(t.gives || []).flatMap((b) => EXO.gainText(b, defs)).map((b) => ({ icon: b.icon, short: b.short, name: b.text, line: 'Bonus' })), ...(end.tech === t.id ? [{ icon: 'goalstar', end: true, name: 'Your ending: ' + end.name, line: end.line }] : [])];
  }
  /**
   * One tree. `spec` is { techs, branches, art, eras, opens(tech, faction), first, unit, lacks(tech, state), ground(tech) }: `lacks` lists what a tech
   * still asks for beside its price as [{ text }], and `ground` everything it asks for as [{ color, letter, title }].
   */
  function web(spec) {
  const { techs, branches, art: ART, eras, opens } = spec, unit = spec.unit || 'science', lacks = spec.lacks || (() => []), grounds = spec.ground || (() => []), byId = new Map(techs.map((t) => [t.id, t])), color = (t) => branches.find((b) => b.id === t.branch).color;
  const emblem = (t) => { const s = document.createElementNS(NS, 'svg'), p = document.createElementNS(NS, 'path'); s.setAttribute('viewBox', '0 0 24 24'); s.setAttribute('aria-hidden', 'true'); p.setAttribute('d', ART[t.id]); p.setAttribute('fill-rule', 'evenodd'); s.append(p); return el('span.med', {}, s); };
  const NW = 252, NH = 72, CW = eras < 7 ? 284 : 302, GAP = 10, LEFT = 14, TOP = 30, LANE = 30, pos = new Map(), lanes = []; let H = TOP; const W = LEFT + eras * CW - 36;
  for (const b of branches) { const cols = {}; for (const t of techs.filter((t) => t.branch === b.id)) (cols[t.era] = cols[t.era] || []).push(t); const n = Math.max(...Object.values(cols).map((c) => c.length)), h = n * NH + (n - 1) * GAP; for (const c of Object.values(cols)) c.forEach((t, i) => pos.set(t.id, [LEFT + (t.era - 1) * CW, H + 21 + i * (NH + GAP)])); lanes.push({ b, y: H, h: h + LANE }); H += h + LANE; }
  /** A line from one tech to the next, in the gaps between boxes: never behind a tech it has nothing to do with. */
  function wire(n, t) {
    const [x0, y0] = pos.get(n.id), [x1, y1] = pos.get(t.id), a = x0 + NW, b = y0 + NH / 2, d = y1 + NH / 2, r = 7, lane = (id) => 12 + (techs.findIndex((x) => x.id === id) * 7) % 36, u = a + lane(n.id), pts = [[a, b]]; if (t.era === n.era + 1) { if (b !== d) pts.push([u, b], [u, d]); } else { const v = x1 - 60 + lane(n.id), c = y1 > y0 ? y1 - 5 : y1 < y0 ? y1 + NH + 5 : y1 - 5; pts.push([u, b], [u, c], [v, c], [v, d]); } pts.push([x1, d]);
    let s = `M${pts[0]}`; for (let i = 1; i < pts.length - 1; i++) { const [p, q, w] = [pts[i - 1], pts[i], pts[i + 1]], l1 = Math.hypot(q[0] - p[0], q[1] - p[1]), l2 = Math.hypot(w[0] - q[0], w[1] - q[1]), k = Math.min(r, l1 / 2, l2 / 2) || 0; s += `L${q[0] - (q[0] - p[0]) / (l1 || 1) * k} ${q[1] - (q[1] - p[1]) / (l1 || 1) * k}Q${q} ${q[0] + (w[0] - q[0]) / (l2 || 1) * k} ${q[1] + (w[1] - q[1]) / (l2 || 1) * k}`; } return s + `L${pts.at(-1)}`;
  }
  /**
   * The tree with its bar and its card. `read()` returns { faction, known, goal, prog, science, cost(tech), line, keys }; `pick(id)` is called when a tech
   * not yet known is tapped. Returns { root, draw, show }.
   */
  function create(read, pick) {
    const board = el('div.board', { style: `width:${W}px;height:${H}px` }), web = el('div.web', {}, board), card = el('div.techcard', { 'aria-live': 'polite' }), bar = el('div.treebar'), root = el('div.tree', {}, bar, web, card); let at = null, over = null, s = null, seen = false;
    const turns = (n) => { const v = Math.max(1, Math.ceil(n / Math.max(0.1, s.science))); return v > LAST ? `${LAST}+ turns` : v + (v === 1 ? ' turn' : ' turns'); }, queue = () => (s.goal ? EXO.techPath(techs, s.goal, s.known) : []), left = (t, q) => Math.max(0, s.cost(t) - (q[0] === t.id ? s.prog : 0));
    const chip = (o) => el('span.chip' + (o.pic ? '.pic' : ''), { title: o.name }, o.pic ? el('img', { src: o.pic, alt: o.name }) : icon(o.icon), o.short || '');
    function draw() {
      s = read(); const q = queue(), key = new Set(spec.main ? EXO.techPath(techs, D.game.endings[s.faction.id].tech, []) : []), svg = document.createElementNS(NS, 'svg'); svg.setAttribute('width', W); svg.setAttribute('height', H); const lines = [];
      for (const t of techs) for (const n of t.needs) { const p = document.createElementNS(NS, 'path'), on = q.includes(t.id) && (q.includes(n) || s.known.has(n)), done = s.known.has(t.id); p.setAttribute('d', wire(byId.get(n), t)); p.setAttribute('class', on ? 'on' : done ? 'done' : ''); lines.push([on ? 2 : done ? 1 : 0, p]); } svg.append(...lines.sort((a, b) => a[0] - b[0]).map((l) => l[1]));
      board.replaceChildren(...lanes.map((l) => el('div.lane', { style: `top:${l.y}px;height:${l.h}px;--c:${l.b.color}` }, el('b', {}, l.b.name))), ...Array.from({ length: eras }, (_, i) => el('div.era', { style: `left:${LEFT + i * CW}px;width:${NW}px` }, 'Era ' + (i + 1))), svg, ...techs.map((t) => {
        const [x, y] = pos.get(t.id), known = s.known.has(t.id), i = q.indexOf(t.id), miss = known ? [] : lacks(t, s), can = !miss.length && t.needs.every((n) => s.known.has(n)); return el('button.node' + (known ? '.known' : can ? '.ready' : '') + (i >= 0 ? '.way' : '') + (s.goal === t.id ? '.goal' : ''), { 'data-tech': t.id, style: `left:${x}px;top:${y}px;width:${NW}px;height:${NH}px;--c:${color(t)}`, 'aria-label': `${t.name}, ${known ? 'learned' : turns(left(t, q))}`, onclick: () => { if (drag > 8) return; at = t.id; if (!s.known.has(t.id)) pick(t.id); draw(); }, onpointerenter: (e) => { if (e.pointerType === 'mouse') { over = t.id; tell(); } }, onpointerleave: () => { over = null; tell(); }, onfocus: () => { at = t.id; tell(); } },
          emblem(t), el('span.what', {}, el('b', {}, t.name, key.has(t.id) && !known ? el('i.key-tech', { title: 'On the way to your ending' }, icon('goalstar')) : ''), el('span.chips', {}, opens(t, s.faction).filter((o) => !o.end).map(chip), known ? '' : grounds(t).map((k) => el('i.kind' + (miss.some((m) => m.kind === k.kind && m.works === k.works) ? '.miss' : ''), { style: `--k:${k.color}`, title: k.title }, k.letter)))), el('small.num', { title: known ? 'Learned' : turns(left(t, q)) }, known ? '✓' : [icon('turn'), turns(left(t, q)).split(' ')[0]]), i >= 0 ? el('i.q', {}, i + 1) : '', i === 0 ? el('u', { style: `width:${Math.min(100, s.prog / s.cost(t) * 100)}%` }) : '');
      }));
      bar.replaceChildren(el('p', {}, q.length ? ['Goal: ', el('b', {}, byId.get(s.goal).name), `, ${turns(q.reduce((n, i) => n + left(byId.get(i), q), 0))} at ${Math.round(s.science * 10) / 10} ${unit} a turn`] : 'Tap a tech to make it your goal. Everything it needs is learned on the way.'), ...(s.keys || [])); tell(); if (!seen && board.isConnected) { seen = true; to(q[0] || techs.filter((t) => !s.known.has(t.id)).sort((a, b) => a.era - b.era)[0]?.id); }
    }
    const to = (id) => { const p = pos.get(id); if (p) { web.scrollLeft = p[0] - (web.clientWidth < 700 ? 24 : CW * 0.8); web.scrollTop = p[1] - web.clientHeight / 2 + NH / 2; if (web.scrollTop < NH) web.scrollTop = 0; } };
    /** The card: the tech under the pointer, else the one last tapped, else what is being learned. */
    function tell() {
      const q = queue(), t = byId.get(over || at || q[0] || techs[0].id), known = s.known.has(t.id), path = known ? [] : EXO.techPath(techs, t.id, s.known), all = path.reduce((n, i) => n + left(byId.get(i), q), 0), list = opens(t, s.faction), next = techs.filter((x) => x.needs.includes(t.id)).map((x) => x.name);
      card.style.setProperty('--c', color(t)); card.replaceChildren(el('div.about', {}, emblem(t), el('div', {}, el('h3', {}, t.name), el('div.dim', {}, `${branches.find((b) => b.id === t.branch).name}, era ${t.era}`), el('div', {}, known ? 'Learned' : [turns(left(t, q)), el('span.dim', {}, ` for ${Math.round(s.cost(t))} ${unit}`)]), ...(known ? [] : lacks(t, s).map((m) => el('div.bad', {}, m.text))), path.length > 1 ? el('div', {}, turns(all), el('span.dim', {}, ` with the ${path.length - 1} before it`)) : '')),
        el('div.gets', {}, list.map((o) => el('div.get' + (o.end ? '.end-tech' : ''), {}, o.pic ? el('img', { src: o.pic, alt: '' }) : el('span.big', {}, icon(o.icon)), el('div', {}, el('b', {}, o.name), o.line === 'Bonus' ? '' : el('div.dim', {}, o.line)))), next.length ? el('div.next', {}, el('span.dim', {}, 'Leads to '), next.join(', ')) : ''));
    }
    let drag = 0, from = null; web.addEventListener('pointerdown', (e) => { drag = 0; if (e.pointerType === 'mouse') from = [e.clientX, e.clientY, web.scrollLeft, web.scrollTop]; }); web.addEventListener('pointermove', (e) => { if (!from || !(e.buttons & 1)) { from = null; return; } drag = Math.max(drag, Math.hypot(e.clientX - from[0], e.clientY - from[1])); if (drag > 8) { web.scrollLeft = from[2] - e.clientX + from[0]; web.scrollTop = from[3] - e.clientY + from[1]; } });
    web.addEventListener('wheel', (e) => { if (e.deltaX || e.shiftKey || web.scrollHeight > web.clientHeight + 4) return; e.preventDefault(); web.scrollLeft += e.deltaY; }, { passive: false });
    return { root, draw, show: (id) => { at = id; draw(); to(id); } };
  }
  return { create };
  }
  window.TechTree = { ...web({ techs: D.techs.techs, branches: D.techs.branches, art: ART, eras: Math.max(...D.techs.techs.map((t) => t.era)), opens, main: true }), web, opens, ART, dot, xy, ring };
})();
