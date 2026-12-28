# Parallel Lives

An open world to walk, drive, fight and hang about in: Miami Beach, an island off its coast, Seoul and Bengaluru. No missions unless you add some.

## Run it

There are two versions, made from the same source.

| | Start | Open |
|---|---|---|
| Single player | `node server.mjs` | http://localhost:8091 |
| Multiplayer, up to 10 players | `node online/server.mjs` | http://localhost:8092 |

There is nothing to install or build. It needs a browser with WebGL 2. The Windows program is the single-player version.

## The start page

A white column with the way in, beside it photos of the three cities that change by themselves. Playing alone you find "Continue" there (if there is a saved game) and "I'm new here"; with others the passkey comes first.

"I'm new here" opens the page for a new life. Bengaluru is chosen; a click on Miami Beach or Seoul starts there instead, and each city has four places to begin. The character stands in the picture and changes at once: American, Indian or Korean, woman or man, 14 shades of skin, six kinds of faces with nine sliders for the bones, facial hair, 12 hair styles in 13 colours, 17 or 18 outfits, most of them in 15 colours, and a laptop bag, a utility bag or no bag. Drag to turn it.

In the game, Thread & Tide in Miami Beach sells other clothes, and the wardrobe at home changes clothes and hair for nothing. Settings ("Your bag") changes the bag.

## Multiplayer

Both ways in, for players and behind the small Admin button, ask for the passkey first, and every page after that has a Back button.

- **Player**: then your username and user password. The first time, choose "I'm new here": the page for a new life (see above), with a name (everybody sees it above the character), a username and a user password (only for logging in). No two players look the same: the server refuses a look that somebody already has. Username and password bring the character back with its money, things and place.
- **Admin**: then the admin name and the admin password. You see all characters and who is playing, and can delete a character. Somebody who is playing is thrown out.

The passkey is in `online/data/settings.json`; to change it, edit the file and start the server again. The admin name and the admin password are in `online/data/admin.json`; a change there counts at once. The server makes both files itself if they are missing. Characters are in `online/data` too, on this computer only. The folder is never committed or uploaded. To make a backup, copy it.

To play over the internet at parallellives.pages.dev (not open yet: until it is decided where its server runs, `online/remote.sh` is locked):

1. Once: `env -u CLOUDFLARE_API_TOKEN npx wrangler login` (a free Cloudflare account; a Cloudflare key saved on the computer is ignored on purpose, it may belong to another account), then `node online/publish.mjs`. This uploads the login page, models, pictures and sounds. The game's code is not uploaded: this computer sends it to a player once the passkey is right. So after changing code (`src`, `content`) only start the server again. Do the second step again after changing the login page (`online.html`, `online.css`, `style.css`, `src/net/main.js`, `src/net/link.js`, `src/front.js`, `content/towns.js`) or anything in `assets`, `vendor` or `fonts`.
2. The server runs on a machine of its own. Without such a machine it can run here: `node online/server.mjs --public`. It needs the program `cloudflared`. No port has to be opened at home. When you stop it, the site says that the server is switched off.

To have it run while this computer is off, put the server on another Linux machine you can reach with ssh (a free one at Oracle is enough: it needs less than 200 MB of memory). Pictures, maps and sounds stay on the site. `online/remote.sh` does it: `use ubuntu@address keyfile`, `setup`, `push`, stop the server here, `players`, `start`. After that, `push` after every change to the code, and `back` for a copy of the players' data in `~/fake-city-backup` (`auto on` does that by itself, a minute after this Linux starts and every six hours). Do not start the server here with `--public` any more then: the site knows one server only, the one started last, and stopping it here would make the site say that it is switched off.

Players see each other, the same people and traffic, the same weather and time. They can fight, shoot and take cars from traffic, but not hurt each other: a blow or a shot stops just in front of another player, explosions, fire and cars do nothing to them, and the game says "Can't hit your friends". People and traffic of the city still can hurt a player. What happens inside shops and buildings (staff, customers, stock) is separate for each player, but players in the same room see each other.

## Places

The game starts in Miami Beach. Everywhere else is a journey away, alone or with other players:

| Place | How to get there | What is there |
|---|---|---|
| Tansy Island | The ferry at Calder Pier (every three hours, pay on board), or your own motorboat or jet ski straight across | A harbour town with shops, a pub, people and boats |
| Seoul | Miami Beach International, over the causeway: buy a ticket at a counter in the hall, then go to the gate | The whole city: palaces and old lanes, markets, restaurants you sit down and eat in, tents and stalls after dark, noraebang to sing in, clubs in Hongdae, all underground lines. You land at Incheon International Airport (Terminal 1; Terminal 2 and Gimpo have flights too) |
| Suwon | From Seoul by car (about 32 km from Gangnam), by underground (Line 1, the Suin–Bundang Line, the Shinbundang Line), by taxi or fast travel | The whole city in its real size, with Yeongtong, Gwanggyo and the towers of Banwol: the walls and gates of Hwaseong, its palace, Ajou University, the Ramada Plaza, Samsung Digital City and the three Samsung DSR towers |
| Bengaluru | The same airport, another ticket | The whole city: Bagmane and the other technology parks, markets, darshinis and pubs, auto-rickshaws, the metro on its viaducts. Traffic keeps left, and you sit on the right in the car |

- **Flying together**: whoever buys a ticket can buy them for the other players in the hall too. Those are asked and say yes or no; nobody is taken along who does not want to. Whoever bought the tickets runs the flight: only they get the keys for take-off (E) and for sleeping (X), and both count for everybody they paid for; the guests sit and watch. If that player drops out of the game in the air, the guests sleep through the rest by themselves and land; if it happens before take-off, or the plane leaves without a guest, the guest gets the keys.
- **One map for the whole car**: players who ride with you see your map in a window beside the game while you have it open, with the search, what you type, what is found and what you look at. Your red line is on their own maps until they get out or you clear it; they cannot take it away, and a place they choose meanwhile is kept for when they get out. Fast travel takes them along.
- **In a city abroad**: open the map (M) and pick a place: follow the red line, go there at once (T), or wave down a taxi and name one. Underground stations have entrances on the street; choose the station on the line map. In Bengaluru you can also ride in an auto.
- People speak the language of the place, with the English underneath. The voices are recorded in advance with a speech model (`assets/voices`, made by `tools/voices`); a line without a recording has the text only.
- Everybody starts with $100,000 in the wallet, which is ₩140,000,000 in Seoul and ₹85,00,000 in Bengaluru (`PURSE` in `src/core/api.js`). Prices are in the money of the country. The way home is the airport again. The game goes on in the city where you stopped.
- **Go inside**: in Seoul and Bengaluru nearly every house has a door (E): homes, offices, schools, hospitals, hotels, shopping centres, places of worship, the old courtyard houses of Bukchon. The towers of Bagmane (Goldstone, Angkor East and West, the blocks of the World Technology Center) have laboratories, canteens and roof gardens, and all of them can be found with the search on the map. On the ground floor of Goldstone Tower B and Angkor West your bag, if you carry one, goes through a scanner, and the gates open only once you have held your ID card on the reader; everybody has that card in a pocket. Floors 2 to 5 of Angkor West ask for the card once more. The buildings of Samsung in Suwon want both as well. In Seoul take the lift up Lotte World Tower, the 63 Building and N Seoul Tower.
- **A room for the night**: at the desk of the Ramada Plaza Suwon you choose a kind of room and the number of nights and get a key card with the number of your room; bed, shower, minibar, telephone and restaurants work, the checkout is at noon. The International House of Ajou University has guest rooms too.
- **Shuttle buses** wait outside the Ramada: one line goes to the Samsung DSR towers, the other to Samsung Digital City, and both go back. Get on with E, get off with F, or skip the ride. All players see the same buses and can ride together.
- **Sushi with friends**: Sushi Suiren in Gwanggyo, Suwon (search “Suiren”), eight seats at the counter and a room for six. Sit down, order the lunch or dinner omakase with E, and one of the two chefs makes one dish after the other and says what it is. Friends can join your course and are served together with you; you see what lies in front of each other, raise your glasses with F, invite others to come by taxi, and one can pay for all. Without paying you can leave too: it goes onto your card.
- Streets, buildings and stations come from OpenStreetMap; most shops and companies have invented names. In the towers of Bagmane and Seoul real companies are named; who has which floor is mostly made up. Heights of many houses are estimates, and the ground is flat, except for Namsan in the middle of Seoul: a real hill you can walk up, with the tower, the eight-sided pavilion and the railings full of love locks. The three tunnels below it are closed for repairs.
- Players in different cities do not see each other, but the chat reaches everybody and the map says who is where.

## Windows program

`dist/Parallel-Lives-Setup-<version>.exe` installs the game as a normal Windows program, with its own window, shortcuts and uninstaller. It needs no server, browser or internet, and asks Windows for the fast graphics card; Settings shows which one is in use. F11 switches between full screen and a window. It keeps its own saved game, apart from the one in the browser.

After changing the game, build it again with `bash desktop/build.sh`. Raise `version` in `desktop/package.json` first, and the new installer updates the installed game and keeps the saved one. `desktop/` holds the program around the game: `main.js` (window, files, graphics card), `preload.js` (what the game may ask of it) and the installer's settings and pictures.

## Controls

| | Keyboard and mouse | Touch |
|---|---|---|
| Walk, look | WASD, mouse | left thumb, right thumb |
| Run, jump | Shift, Space | buttons on the right |
| Use, talk, go in | E | tap the label |
| Leave a conversation, a counter or a question | X or Esc, or click Leave | tap Leave |
| In a car: offer somebody a lift, take the offer back, let them out | E | tap the label |
| Take any car or motorbike, or get out | F (whoever drives gets pulled out) | tap the label |
| Jump into the sea, climb out | E at a railing or a quay wall; from the beach just walk in | tap the label |
| Hit, fire, throw | left click; hold it, or right + left, for a heavy blow | red button |
| Aim; guard with bare hands or a blade or club | right click (just before a blow lands: parry) | aim button |
| Dodge in a fight | Space | |
| Choose a weapon | mouse wheel, 0 to 9 (again for the next of that kind), or hold Q | weapon button |
| Zoom of the hunting rifle | mouse wheel while aiming | |
| Phone | up arrow (when playing together it opens the chat, with a button to find a person), or Tab for all apps | phone button |
| Talk to players close by (multiplayer) | ~, the key left of 1 | |
| Map | M; the game goes on behind it: WASD still walks and drives. Click a sign or any spot on the map to go there | Map on the phone |
| Search the map | / or click the field: places, streets, stations, parks, shops around you. Spelling need not be exact. A click on a suggestion shows the place, a click on its pin chooses it | tap the field |
| Fast travel to the place chosen on the map | T while the map is open, or the button | the button |
| What is in your pockets | I | Pockets on the phone |
| Near, far, first person | C | |
| Wave, then dance | X, X again | |
| Zoom | Z | |
| Pause | Esc (when nobody is talking to you) or P; Esc again goes back to the game. The music stops meanwhile | menu button |

In a car: WASD, Space for the handbrake, H for the horn, R and Q for the radio. F stops first and then gets out; above about 30 km/h you jump. On a motorbike Shift with W lifts the front wheel, and a hard crash throws you off. With a pistol, revolver, submachine gun or sawn-off shotgun in hand, the mouse aims and fires out of the window.

Every shop is open, day and night. You can see through the window who is inside, and it is the same people when you go in. E at a shelf puts something in your basket, E at the counter pays, orders or asks for a service. Walk out without paying and the owner will remember it.

Giving somebody a lift: stop next to a woman on the pavement and press E, or ask in a conversation. If she says yes, she gets in, or climbs on behind you, and tells you where to. Press E while standing still to suggest coffee, the sea, the park or the Ferris wheel. Drive badly and she wants to get out.

Finding each other (multiplayer): the other players are on both maps, with their initial in their own colour. M lists them with how far away they are; click one to see the way there. The same list is on the phone (up arrow, "Find a person"), and a private chat has a Find button. The way goes along when they move.

Talking to those close by (multiplayer): ~ opens a line to type in, Enter says it, Esc or ~ closes it. Players within 30 metres see it on the left of the screen as `[Name] text`; it fades after a while, and ~ shows it again. It is not saved.

Chat (multiplayer): the up arrow brings up the phone with the chat. There is a group for everybody, "Group Chat (all members)", and a private chat with everyone who has been in the city, online or offline. A new message shows as a notification, and the up arrow opens it. Enter sends, Esc puts the phone away. Messages to somebody who is offline wait for them. The messages are kept unencrypted in `online/data/chat.json`, so whoever runs the server could read them, private ones too.

Giving other players a lift (multiplayer): stop near them and press E. Everybody close by gets the offer. They press E to get in, or X to say no, and are shown to a seat of their own. E again takes the offer back.

| Vehicle | Players, with the driver |
|---|---|
| Sedan, hatchback, taxi | 4 |
| SUV | 6 |
| Van, motorbikes | 2 |
| Bus | 10 |

As a passenger, press F to get out. If the car is moving, the driver is told, and you get out as soon as it stops. F again while it moves is a jump. When the driver gets out, everybody does. The driver can also let somebody out with E.

In the water: WASD to swim, Shift to swim faster. The current turns you back far out.

Blood can be switched off in the menu.

If the browser will not capture the mouse, dragging looks around and a click hits or fires.

You start with every weapon. Ammunition refills when you go home and when you pick up what people drop, or set it to endless in Settings. Health comes back slowly up to 60 of 100; food gives you more.

## What is where

- `content/` is everything you would want to change: the map, shops, people, what they say, rooms, activities, missions.
- `src/` is the engine: `world` (city and buildings), `life` (people, traffic), `play` (you, weapons, cars), `ui`, `core` (the `game` API, saving, missions).
- `assets/` holds models, textures and sound. `tools/` holds the scripts that made them.
- What people say aloud is in `assets/voices` (see `tools/voices/README.md`) and is played by `src/voice.js`; short remarks when something happens are in `content/reactions.js`. After changing a line of text, record it again, otherwise it is only a subtitle.

`SOURCES.md` lists where everything came from.
