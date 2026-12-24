## Context

Mockup M7. Page: `docs/mockups/factions.html`. Data: `data/factions.json`. People: `tools/blender/build_leaders.py`.

## Decisions

- **A faction is an idea** held on the voyage, never a nation, a look or a body. People of any background belong to any faction.
- **A doctrine** is one rule nobody else has, with a gift and a cost. Double Shift, Open Water and keeping native growth are played in the city mockup. The rest are written only.
- **A leader stands in a place that is theirs**, an interior or a landscape, never on the game map (owner, 2026-12-22). Each has a silhouette, a face and an outfit of their own.
- **People** are sculpted by `tools/blender/build_leaders.py` from a table of measurements: solid forms joined and cut as distance fields (`sculpt.py`), hair as real strands, clothes with their own weave. No MakeHuman and no other body.
- **The person is live, the place is a picture** (owner, 2026-12-22: "These characters should be live in engine, rigged and animated"). `tools/blender/rig_leaders.py` thins the sculpt, bakes its materials onto its own unwrap (color, normal, occlusion with roughness and metal), hangs it on 53 bones set at the joints it was sculpted from, and gives the face fifteen small shapes ("Expressions are mixes of small shapes"; six on the second set). The pattern on cloth is looked up from the dense sculpt, so thinning blurs nothing. `tools/pack_leaders.py` makes it small.
- **Budget**: 150,000 triangles and 7 MB a leader, one loaded at a time, pinned by `tests/leaders.test.mjs`. Not measured on a phone.
- **Hair** is solid tapered locks, never flat cards, lit as one soft mass.
- **Motion is turns away from the sculpted pose** (`data/leader_moves.json`, `lib/leader3d.js`): breathing and a slow shift of weight, a blink, eyes and head on whoever is looking, and three moves each: Greet, Agree, Refuse. Feet stay planted, and a hand on a pole or a hip stays there, by a two-bone reach. A line's vowels open the mouth and m, b and p close it.
- **One film for both**: the live figure is lit by the lamps its place was rendered with, and toned as Blender tones, so it sits in the picture.
- **Whole people, nothing clipping** (owner: "these characters need legs man", "We want full chars", "Watch out for geometry clipping"). `tools/blender/leader_fit.py` measures how deep anything goes into a face, hand or foot. The limit is 4 mm.
- **Faces and bodies, second round** (owner: "The eyes can be improved. They are small and beedy, we can make them more expressive. Lips are messed up on all of these", "suniva is missing body geometry underneath her clothes. Like you can see through seams where she should have skin").
  - Eyes: a ball about a quarter larger, a bigger iris with a dark ring, and lashes that follow the lid. One function, `Head.lids`, places the lid for the sculpt, the lashes, the paint and the blink.
  - Lips: `Head.mouth` places them for the sculpt, the paint and the speech.
  - Third round (owner: "Suniva eyes too big. All of them still have funny sausage lips lol. Look up some references ok civ 5 and civ 6"). Six Civ VI leader portraits were held beside ours, to look at only. What they do, and ours now does:
    - Lids: the upper one crosses the top of the iris, with a shaded lid and a fold above. White all round an iris is a stare.
    - Lips: a small step from the skin's own color. The upper is a thin plane in shade with a crisp edge. The lower is full in its middle and runs into the chin with no edge.
    - The line between them is about as wide as the pupils are apart, and ends in a tuck in the cheek, past the color.
  - Fourth round (the owner picked "Mouths and eyes", "Face shape and skin", "Hair and beards" and "Bodies, hands, clothes", for "All seven"):
    - Hair: `swathes` makes broad locks, flat behind and ridged in front, that overlap into one mass. They replace the thin sticks. The page draws fine comb lines along each lock (`strands` in `lib/leader3d.js`). Brows, beards and mustaches are made the same way.
    - Heads: about a tenth narrower and longer, with a firmer brow, cheekbone, nose bridge and jaw. Eyes are smaller and sit deeper.
    - Skin: hollows are painted warm and dark, ridges catch light, and the brow, the middle of the face and the jaw each have their own tint.
    - Light: less fill, a stronger key and rim, and the place behind a sixth darker.
    - Clothes: printed patterns are sampled five times a point, so an edge shows no steps. The Tidewright sash knot has flat cloth tails.
  - Names (owner: "I dont know anyones name, hard to refer to them, put name underneath portrait"): every leader portrait has the first name under it, on Factions and on Interface.
  - Even beards (owner: "beard is uneven"): a mustache or goatee is combed on one side and mirrored. `lopsided` in `rig_leaders.py` measures each beard's two sides, and a test allows 10% between them.
  - Body: `Head.bust` sculpts the neck, collarbones, chest and shoulders under every outfit.
  - Cloth inside other cloth is cut away before the model is finished (`tucked`), so an under layer cannot poke through or flicker.
  - `faults` looks at the finished model from 14 sides and measures holes and flicker. The test allows 3 square centimetres of each.
  - Paint: a triangle too thin to own a texel wears its neighbor's paint (`lend`). Left alone it showed as a black or white sliver on plain cloth.
  - Hard rings on a wrist (a cuff, a lit stripe, a rolled sleeve) ride the forearm whole, and a sleeve ends inside its cuff. Each leader is looked at in the middle of a gesture, not only standing: a cuff that is whole at rest can tear in a wave.
- **The future, fifth round** (owner: "more futuristic factions", "Ilse has weird bones in her cheeks lol"). Each leader keeps their face, stance, color and idea. The clothes are now gear:
  | Leader | Was | Is |
  |---|---|---|
  | Ilse | pleated gown, paper ruff, gold chain | a sealed coat with a hard yoke, a collar of vote slates, live tallies down both edges |
  | Wren | cape and skirt of leaves | a field suit under grown shell plates with moss between them, glass pods, a listening dish |
  | Tomas | leather apron | a lifting frame: shoulder yoke, pistons, hip and knee motors, heat tiles |
  | Anders | greatcoat, braid, candle lantern | a pressure coat with lit clasps, a chest instrument, a beacon |
  | Sunniva | seven robes | a sealed coat, a bandolier of glowing memory cores, a forearm reader |
  | Mateus | tied sash, rope, shorts | a dive suit, a hard float ring, a breather with two hoses |
  | Ada | already there | unchanged |
  - Places: a voting chamber with a live board (was a wooden hall), a core vault (was a library), a lit composite pier (was planks and string lights).
  - Cheeks: `full` in `leader_kit.py` fills the side of a face from cheekbone to jaw.
- **A second set to compare** (owner, 2026-12-22, of the reference council's portraits: "did you look at these leaders? make another batch so I can compare the two sets"). The same seven people, sculpted again by `tools/blender/build_leaders_2.py` on the same kits, kept in `people/2/`. Set 1 is unchanged. The page has Set 1, Set 2 and Compare.
  - What the reference does: real adults, calm faces, plain clothes with one striking thing near the face, one strong light, a dark quiet place. None of its people, clothes or places are used.
  - Proportions (`real` in `leader_kit.py`): the nose and mouth sit about 8 mm lower, the jaw is about 25 mm narrower, the iris is a quarter smaller, and a head is 5 to 10% smaller on its body.
  - Eyes (owner: "Eyes are still weird", "Their eye sockets have a kind of weird shape"): set 1 scoops a round bowl and sets a ball in it. Set 2 has no bowl. The lids wrap forward over the ball, the opening is an almond, only the corner by the nose and the crease under the brow are deep, and the lower lid runs into the cheek.
  - Skin: less red, uneven in tone, with fine painted lines by age. Its paint is 2048 texels a side, twice set 1's.
  - Hair: finer, closer locks that fray at the sides and the end.
  - The one thing: Ilse a slate of live votes, Wren a grown listening shell, Tomas a respirator, Anders a bulwark collar, Sunniva a reading band, Mateus a breathing collar, Ada nine lights set in the skin.
  - No MakeHuman (owner: "I don't like how make human looks"): both sets are our own sculpts, and `tools/check.sh` fails if it is named in the data or the pages.
- **Set 1 goes forward, with new eyes** (owner, 2026-12-22: "Set 1 with new eyes"). Faces, hair, gear and places are set 1's. The eyes are set 2's, asked for by `lidded` in `leader_kit.py`: no bowl, lids that wrap the ball, an almond opening. The ball keeps set 1's size and the iris is an eighth smaller, so they stay expressive and do not stare. Skin paint is 2048 texels a side.
- **The interface changes with the faction** (`ui-kit`).
- **Not done**: a voice, cloth that is simulated (a skirt only lags and settles), the clipping measure while moving, more than one person for each faction.

## Open questions

| Id | Question | Built this way for now |
|---|---|---|
| F1 | Names and beliefs | The seven drafts |
| F2 | How far they differ | One rule, a gift, a cost, eight units, a district |
| F3 | Who writes the culture | Claude drafts, the owner corrects |
| L3 | The style of the people | Stylized and detailed |

L6, which set of leaders, is answered: set 1 with new eyes (owner, 2026-12-22).

L4, how leaders reach the screen, is answered: live, rigged and animated (owner, 2026-12-22).

## The head

Owner, 2026-12-22, of set 1 with new eyes: "No, super uncanny still lol". Then: "It's all about topology in 3d face modeling show
your topology", "michelangelo sculptures have the best reference", "Classical Renaissance era probably best".

- **What was wrong.** With paint and hair off and one side light, all seven shared one skull: a light bulb with the nose and mouth
  jammed high over a cupped chin, a flat profile and eyes flush with it. The mesh was a thinned field: random triangles, no loops.
- **The skull** (`Head.form_q`, `form=1` in `leader_kit.py`). Equal thirds from hairline to brow, nose and chin, eyes halfway up,
  ears across the middle third. From Michelangelo's David: a brow that overhangs, a nose with a flat front and turned sides, lids
  with thickness, a broad cheek, a ball of a chin. The calmer lids and smoother volumes are from fifteenth-century portrait busts.
  The casts were looked at in museum photographs. Nothing was scanned, traced or copied in.
- **The topology** (`face_mesh.py`). The first version was a grid with holes cut for the eye and mouth, and the owner sent a picture of
  a face built properly: "your topology compared to proper topology", "do you see the difference?". It is now nested closed loops
  round what moves:
  - loops round each eye, closing in on the lids;
  - a mask round both eyes, over the brow and across the bridge;
  - a loop over the nose, down the cheeks and under the chin, the line a smile folds on;
  - inside it, loops round the mouth, from under the nose to the chin, that run on behind the lips;
  - a patch on the cheekbone, in the fork between the mask and that loop;
  - the outline of the face, from hairline to jaw, round it all.
- **The crown is the lid of a box, not a dome** (owner: "notice how the head is more box than a dome", "in terms of topology not
  geometry"). The brow's columns run straight on over the top and down the back, and turn at four corners. No point has lines
  closing on it like a pole.
- **Human proportions** (owner: "adjust portions so they are closer to human protions"). Brow to nose equals nose to chin. The lips
  meet a third of the way from nose to chin, where it was a quarter. The skull is 6% wider and deeper. Eyes are 5% smaller, the
  mouth 6% narrower, and a broad nose is half as far from the average as before.
- **The nose** (owner: "oh the nose topology is not quite right"). The ball of the nose is its own region: a strip over the tip and back
  along the underside, a loop round each wing, another over its swell, and on to the nostril and up inside, where it goes dark.
- 9,932 quads, 64 points where other than four edges meet, all where loops part. `face_mesh_check.py` proves it closed, quad-only,
  even, and free of folded or crossing faces round the nose and eyes, and that no nostril grooves the lip. It runs on the seven
  leaders' own faces and five other shapes.
- **References** were looked at only: the owner's picture, and the preview picture of the head study they linked (Sketchfab, "Human
  Head Topology (Female)", CC Attribution). No model was downloaded, traced or used.
- **What that buys.** Lids close along their own loops. The mouth opens on a dark inside and a row of teeth, where before the lips only stretched.
- **Brows** are one soft mass a side. No curl hangs over a face.

## Life and character

The first heads on this net lost their expressions, and the owner said so: "you blanked the changes, so overall it looks worse",
"make their face more full of life and characteer". So:

- **An expression is part of the sculpt** (`Head.mime`), set side by side in millimeters: each brow, each corner of the mouth, a nose
  once broken. The net stays even underneath, and the check measures it with the expression taken off.
- **Brows** are overlapping locks that stand up by the nose. A smile lifts the cheek and deepens its fold. Age gives crow's feet,
  forehead lines and bags. Each eye catches a window.
- **Marks** belong to one person: Ilse's and Sunniva's moles, Wren's freckles, Tomas's scar and soot, Anders's cut brow.
- **The mouth lies a third of the way from nose to chin** (owner, of Wren: "The green lady's mouth is too low"). It lay at 0.46 on
  Wren and about 0.41 on the rest; all are now at 0.34 to 0.36, and the check refuses a mouth outside 0.29 to 0.40 by its own measure.
- **Age lines and scars** are painted as well as sculpted, since they are finer than the net.
- **It keeps moving**: between gestures a brow lifts, a smile warms or fades, a blink doubles. `lively` in `data/leader_moves.json`
  says how much.

| Leader | Wears |
|---|---|
| Ilse | One brow up, half a smile: this argument has been heard before |
| Wren | Both brows up, a crooked grin |
| Tomas | A scowl with a joke behind it |
| Anders | Deep furrows, one brow doubting |
| Sunniva | One brow high, a smirk to the other side |
| Mateus | A wide lopsided grin that fills the cheeks |
| Ada-of-Nine | Two feelings at once, a little of each |

## One general face

The owner tried "a different approach to faces": a drawing of Wren came first, and her head was bent to lie over it ("Overlay her image
on top of yours. If you do this right it should be exact feature wise"). It looked right from one camera and wrong from the others: "the
nostril is messed up , worse, the cheecks are messed up worse". The owner named the fault: "overfitting, means you made adjustments to fit
the image, but they arent meaningful or needed adjustments to make the work beter as a whole". So the bend and its marks are gone, the
drawing is a guide to appeal only and is not in this repository, and one sculpt serves all seven (owner: "Rebuild all seven").

- **What is general**: lips that close and roll into the skin, round nose wings with a crease, open nostrils, lid rims, a faint philtrum,
  a dark lash line, smile folds that grow with age, and shade that is lighter on a young face. No setting turns them on for one leader.
- **What is a person's own**: the head's proportions, expression, marks, freckles, blush, `plump` cheeks, and the mouth.
- **Nostrils have one size**, `Head.nares`, read by the sculpt, the net's loops and the dark inside. When the sculpt and the net each had
  their own, the nose folded.
- **Mouths differ by character**: fullness of each lip (`upper`, `lower`), the peaks (`bow`), width (`mouth`), corners (`smile`, `grin`).

  | Leader | Mouth |
  |---|---|
  | Ilse | Wide and firm, a full lower lip, one corner tucked up: a speaker who has heard it before |
  | Wren | Wide, both corners up, one higher |
  | Sunniva | Narrow, a thin upper lip, level but for one corner: a keeper who does not say all she knows |
  | Ada-of-Nine | Small, the two lips nearly equal, one corner up and one down |
  | Mateus | Wide, open-hearted, a thinner upper lip under the mustache |

- **Brows**: a heavy brow (Tomas, Anders, Mateus) is two rows of rough short locks; a finer one is a single shape with stray hairs. Each
  keeps its leader's angle, and no brow is its neighbor's twin.
- **Tomas's gray strands** are dealt by a generator of their own, a chance to each strand's number, so a change to the lips no longer deals them again.
- **Teeth** wait behind closed lips, and come down and forward as the mouth opens, farther under a fuller upper lip, so a speaking mouth is never
  only a dark hole. Behind them lies a tongue that goes down with the jaw, in a deep red mouth, not a black one. Wren refuses with her chin level, so hers show too.
- **Freckles** are measured along the skin, so they stay round at the temple.
- **What the owner corrected**: no dimples, but lip corners pressed in ("Yours kind of just forms a sharp smile"); a jaw with a corner
  ("too round"); no cup on the chin; "rounder cheecks rounder lips"; then a slimmer
  jaw ("your version has a chubby fce").
- **Lips part along the net** (owner: "you didnt do a very good job seperating polygons for the mouth"). Each lip point takes its side from
  the loop it belongs to (`face_mesh.part`), not from where it lies, and the net check fails on any that would open with the wrong lip.
- **She listens elsewhere**: eyes and head off to her left until she speaks (`aside` in `data/leader_moves.json`).
- **A ready-made head was tried and dropped** (owner: "your scult is getting beter, . B is really bad deformed lol"): the sculpt goes
  forward, and the rule in `CLAUDE.md` against ready-made bodies stands.
- **A lamp behind does not shine through a head.** It had lit the side of the nose and bleached the far hair. A drawn shadow for each lamp
  cost about 45% more per frame in the software renderer, so the skin and hair shaders only take light from behind where they face it.
- **Lips that close** (owner: "lips kinda need work"). They met 5 mm behind their fronts, so the line was a slot with teeth in it, and the
  lower stood 6 mm past the upper. They now meet at the front and touch for 3 mm behind it, with one soft bow and tucked corners.
- **Expressions are mixes of small shapes** (owner, 2026-12-24: "realistic smiles, not manic ones", "try differnt face shapes for different
  expressions"). `shapes` in `rig_leaders.py` holds what one muscle group does; `faces` in `data/leader_moves.json` mixes them; `swell` and
  `wear` in `lib/leader3d.js` time and add them. The second set keeps its three older shapes.
  - Shapes: `smileL`, `smileR` (one corner out and back more than up, both lips longer and thinner, the cheek pushed over the fold), `grin`
    (the lips part along a smile with the jaw still), `squint` (the lower lid turns up over the ball, the cheek rises, the skin past the corner
    gathers with age), `press`, `frown`, `sneer`, `wide`, `knit`, `worry`, `browL`, `browR`, and `blink`, `open`, `round`.
  - A corner that only goes up makes a clown's mouth, and a wide mouth under resting eyes looks manic: every warm mix carries its share of `squint`.
  - Eleven expressions: polite, warm, beam, wry, stern, cold, doubt, sorrow, scorn, startled, musing. A leader may change a mix for themselves.
  - The mouth goes first and the eyes follow. It comes slowly, swells once while held, and the mouth lets go before the eyes do.
  - A move lists what is felt and when (`feel`); a leader has a way of moving (`manner`), a resting face (`rest`) and thoughts that cross it
    while you wait (`muse`). Neither shows through an expression that is meant, so nobody smiles while they say no.

  | Leader | Greets | Agrees | Refuses |
  |---|---|---|---|
  | Ilse | Polite, eyes late | Warm, small | Stern |
  | Wren | Listening, then a crooked smile | Warm | Sorrow, then stern |
  | Tomas | Doubt, then warm: eyes, cheeks and brows over the beard | Warm | Stern |
  | Anders | Cold, then barely polite | Barely polite | Cold |
  | Sunniva | Startled, then warm | Polite | Sorrow |
  | Mateus | Beams, with teeth | Beams | Doubt, then scorn |
  | Ada-of-Nine | Polite, both sides exactly alike, no eyes in it | The same | Cold, then the ninth mind's wry smile |

- **Teeth are separate**: the front pair widest, a dark gap between each two, gum above, darker toward the back (`row`, `enamel` in `face_mesh.py`).
- **A nose is one form**: the tip was a ball far wider than the bridge, with a gutter down each side, and the blush was painted at more than
  full strength on it. The bridge now widens into the tip, a sloping plane joins it to the wing, and the blush is soft.
- **No stray paint at a seam**: texels between two patches of the unwrap took paint from a place halfway between them, which drew gray
  scraps along lips and lids. The lookup now has no margin, and the gaps are filled from the patch beside them. Teeth and tongue have colors of their own.
- **Hair seen edge on stays hair**: the lamps behind had turned it white-gray at the temples (`sheen` in `lib/leader3d.js`).
- **Lips stay near the face**: both come out less, and the upper runs into the skin over it at one slope. A dent there had read as a mustache.
- **Lower lids** (owner: "some work to do for thelower eyelid too"). On all seven the lower lid is a flatter curve with a thickness of its
  own: a pale wet rim, a fine lash line, a lit roll under it and a soft crease under that, instead of a dark line round a bowl.
- **Small features** (owner: "philtrum is quite prnounced, melolabial folds folds are subtle, but you can see the lines forming, and subtle
  dimple of the chin", "the rounded nostrils also make for a more volume defined nose"). Cut as strong as the drawing had them, the philtrum
  and chin dent read as scars in side light. The philtrum is now a shallow dip, the folds are faint, and the chin has no dent.
- **Curls are clumps of broad ribbons** (owner: "keep improving wren, make her pretty"). `mane` in `leader_kit.py` starts from one closed
  volume of hair, open round the face and resting on the shoulders, which shows dark red in the gaps. Over it lie clumps of 3 or 4 flat
  ribbons in three layers, long and wide underneath, a few short and loose on top. A clump shares its wave and stays together, and each
  ribbon tapers at both ends and leans the way its neighbors do: hard hooks read as thorns. Her band is fitted to her brow and to the hair behind it. Clumps cross the parting, band and temple. Hair rests on the cape, and keeps clear of
  the throat and of the raised hand, with her head level or tilted toward it. A dark lining seals the neck ring to the suit.
- **Resting lids**: `lids` in `leader_moves.json` lowers a leader's upper lids at rest, by a share of a blink. Wren's is 0.2.
- **A leader may have lamps of their own**: `light` in `data/leader_moves.json`. The first lamp casts the one drawn shadow, for a phone's
  sake. Wren's are a warm key, a weak pink fill and two rims. `aside` takes a fourth number, the head's tilt: hers is lifted.
- **Hair is a combed mass** (owner: "not all hair needs to be like driplets"). `leader_kit.cap` lays one skin of hair on the head: its columns
  run the way the hair is combed, with soft furrows, or tight curls for Anders, and it ends in uneven strands. All but Wren's curls, the
  long beard and tail on Tomas, the mustaches, and the plaits, coils and topknot use it.
- **No painted scalps** (owner: "I dont like spraty painted heads", "make the hair fit those spots!"). The scalp was tinted near every hair
  root, past the hair's edge. It is now tinted only under hair well inside that edge, and Tomas's hair runs down into the beard.
- **Gaps in a baked texture are filled** with the color beside them (`rig_leaders.flood`), or a black scratch shows along each seam.
- **The side of the eye is one plane** (owner: "side of her eyes are messed up"). Three things were wrong, on all seven. The finished mesh
  averaged its light over long thin faces outside the eye, which drew a crescent there: `true_light` in `rig_leaders.py` now takes each
  point's light from the sculpt itself. The shell round the eyeball stopped short of the temple and left a hollow: a pad fills it, and the
  lid folds fade before the corner. And the lashes ended in a blunt stub: the outer ones start and end in a point.
- **Teodora Quill, First Pilot of the Loft**, is from the weightless spine, where there was no floor. A light pressure suit with a bearing ring at
  every joint, a harness that takes the pull of two folded fans, boots with a grip strap over the toes, and one hand on a grab handle out
  of habit. The place is a landing deck among masts, over cloud. Long face, high nose, one brow always a little up. A dry smile.
- **Marek Ondura, Door Captain of the Sixth Deck**, cut a way out of a burning deck that the ship had sealed. A fire coat with shining bands, a
  piece of the door on one shoulder with the deck's number, the valve wheel that would not turn from inside, and the cutting mask in one
  hand. The place is the breach itself, its edge still hot, with daylight beyond. Heavy brow, a nose broken once, a healed graft on the
  jaw. Guarded, and half a smile at most.
- **Bastian Roe, First Up of the Wakened**, slept the whole way and was woken first. A quilted sleep suit with its heat lines still lit, a rolled
  collar, the feed port on the chest and berth number 0001. A hot flask in one hand, for whoever wakes next. The place is the hall of
  berths. Warm, tired, slow to smile.
- **Liriope Sandh, First Patient of the Remade**, had every change made to them first. A close suit braced outside by white bows, bare forearms,
  a fine healed line down the face and remade green eyes. The place is the clinic. Calm and exact, and warm only when it is earned.
- **Domenico Asante, Broker of the Carriers**, carries for everyone and is owed by most. A ribbed cargo jacket worn open, three locks on a cable,
  one for each contract still open, and the price slate held where it can be read. The place is a clearing house of freight. Broad and
  quick to smile, quicker to be insulted.
- **Halima Trevanion, Mission Lead of the Outbound**, runs a launch at all hours. A launch suit open at the neck ring, a headset, a checklist
  on the wrist and one hand up for silence. The place is the gantry at dusk. Quick, bright, and stops everything with one word.
- **Eleven, First Steward of the Attendants**, is a machine that votes. A made face with its seams left to show, a white shell crown and plates over
  a dark sheath, and nothing that pretends to be skin. The place is the hall where the others stand. Still, even on both sides, polite.
- **The last five have a file of their own** (`tools/blender/build_leaders_3.py`), on the same kit. Nothing of the nine before them is rebuilt.
- **The new leaders have one set.** The second set was made to compare the first seven, so the Set and Compare keys hide for the rest.
- **A leader may go out in pieces.** The artifact host could not review Liriope's model as one text file, and shut visitors out of the whole
  page while it was there. It gave no reason, and saving the textures again did not help. `gltfPieces` in `tools/mockups/gltf_text.mjs`
  sends the six textures as the pictures they are and the rest in stretches of 1 MB, and `Leader3D.unpack` puts the same model back
  together. Only the models named in `IN_PIECES` (`publish_list.mjs`) go out this way.
