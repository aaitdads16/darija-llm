# Reviewer guide — Darija eval panel / دليل المراجعين / Guide des relecteurs

This guide exists in four versions with the same content. Read the one you
prefer: **English**, **Français**, **Darija (Arabizi)**, **الدارجة (بالحروف العربية)**.
You received this guide plus ONE file, `reviewer_X.csv`, with 85 items.
Nobody else has exactly your file: every item is reviewed independently
by two people, and your honest judgement is the whole point.

---

## English

### What is this project?

We are building a test set ("eval") that measures how well AI models
understand and write Moroccan Darija — in Arabizi (Latin letters, like
WhatsApp messages), in Arabic script, and mixed with French the way
Moroccans actually write. The 170 draft items were written by an AI, so
some of them are wrong, unnatural, or from the wrong region. **Your job
is to tell us which ones sound like a real Moroccan wrote them, fix the
ones that are close, and throw out the ones that are wrong.** Nothing in
the test set counts as correct until native speakers like you approve it.

### What you do, step by step

1. Before starting, the whole panel does one calibration session together
   (45–60 minutes, organised by Aymane): you score 10 example items
   together and agree on what the scores mean. Do not start your file
   before that session.
2. Open your `reviewer_X.csv` in Excel, LibreOffice, or Google Sheets.
   Arabic-script text should display correctly; if it shows as strange
   symbols, tell Aymane before doing anything.
3. For each of your 85 rows, read `prompt` (the test question/message)
   and `expected_reference` (the draft answer/label, plus what the item
   is testing). Then fill in:
   - `verdict`: exactly one of `accept`, `correct`, `reject`
     (these English words, lower case, whatever language you read this in);
   - `corrected_text`: only when needed — see the rules below;
   - `region_tag` and `register_tag`: pre-filled; leave them if they are
     right, change them if they are wrong (allowed values below);
   - `notes`: start with your authenticity score `auth=1` to `auth=5`
     for the prompt, then any flags or explanation.
4. Do not change the `item_id`, `task`, or `prompt` columns. If the
   prompt needs fixing, write the fixed version in `corrected_text`.
5. Save the file as CSV (UTF-8), keep the same file name, and send it
   back to Aymane.

### Time, pay, and practical points

- **Time:** most items take 1–2 minutes; regional and code-switch items
  take 2–4 minutes. Your 85 items should take roughly **2 to 3.5 hours
  total**, plus the calibration session. Split it into 2–3 sittings;
  tired reviewers stop hearing what sounds wrong. Time your first 10
  items: if they take much longer than ~2 minutes each, tell Aymane.
- **Pay and deadlines:** this guide does not set them. Whatever you
  agreed with Aymane separately is what counts. If nothing was agreed,
  ask him before you start — do not assume.
- **Work alone.** Do not discuss items with the other reviewers until
  everyone has finished, and do not look at anyone else's file. Two
  independent opinions are worth more than one shared opinion.
- **Do not paste items into ChatGPT or any AI tool**, and do not share
  your file. These items are a test set; if they leak into AI training
  data, the test stops measuring anything.
- Your judgements may be published as part of an open eval set. You will
  be credited by name or by pseudonym — your choice, tell Aymane — and
  you can withdraw your annotations before the set is frozen.

### The three verdicts, with examples

*(Examples are invented for this guide.)*

- **`accept`** — the prompt is natural Darija (right script, register and
  region as tagged) and the reference/label is right.
  Example: prompt `Salam, kif dayr? Labas 3lik? Chno ghadi dir had l
  weekend?` tagged casual Arabizi → `accept`, `auth=5`.
- **`correct`** — the idea is fine but something is off: a word, the
  spelling, the region, the reference. Write the full fixed version in
  `corrected_text` and say what you changed in `notes`.
  Example: prompt `سوف أذهب إلى السوق غدا، واش بغيتي تجي؟` tagged as
  Darija. Most of it is actually MSA (فصحى) with one Darija phrase →
  `correct`, `corrected_text` = `غادي نمشي للسوق غدا، واش بغيتي تجي معايا؟`,
  notes: `auth=2, msa-not-darija`.
- **`reject`** — unnatural, wrong region/register, ambiguous (two
  defensible readings), or unfixable. Rejected items leave the set.
  Example: a `regional` item asks about a word you have never heard
  anyone in that region say, and you cannot write a natural sentence
  with it → `reject`, notes: `auth=1, never heard this in my region`.
  That is valuable information, not a failure on your part.

### What to write in `corrected_text`

- Verdict `correct`, prompt is wrong: the **full corrected prompt**
  (not just the changed word).
- Only the reference/label is wrong: `REFERENCE: <corrected reference>`.
- Both are wrong: `PROMPT: <corrected prompt> | REFERENCE: <corrected reference>`.
- **`regional` items:** always write in `corrected_text` what the word or
  expression means **and one natural example sentence** using it, even
  when your verdict is `accept` — that meaning is currently missing and
  you are the source for it. `accept` = "yes, people in the tagged
  region really say this"; `correct` = "real word, but wrong region /
  register / spelling — here is the right one"; `reject` = "not used
  there, or I have never heard it".
- **Translation items with no reference** (`mt_en_darija`): write your
  own Darija translation in `corrected_text`; your verdict judges
  whether the prompt itself is a fair, clear item.
- **Transliteration items:** if several Arabic-script spellings are
  acceptable, list them in `corrected_text` separated by ` / ` instead
  of forcing one spelling.

### "Sounds like a real Moroccan" — the authenticity score

In `notes`, start with `auth=` plus a number for the **prompt itself**:

- **5** — "I could have written this, or received this message."
- **4** — Native-like; one small tell (odd word, unusual spelling habit).
- **3** — Understandable Darija, but translated-feeling or
  textbook-flavoured; a Moroccan would rephrase it.
- **2** — Mostly MSA or French with Darija words sprinkled in.
- **1** — Not Darija, or incomprehensible.

Judge word choice, grammar, spelling habits, and where French words
appear: Moroccans switch to French at natural points (nouns, set
phrases, whole clauses), not randomly word by word. A sentence can be
grammatically correct and still score 2 if no Moroccan would write it
that way.

### Rules that matter most

1. **Spelling variation is not an error.** Arabizi has no official
   spelling: `chhal`/`shhal`, `bghit`/`bgheet`, with or without
   digit-letters (3, 7, 9, 5) can all be natural. Accept variants;
   only correct spelling that no Moroccan would write.
2. **Judge the tagged region, not your own dialect.** If an item is
   tagged `north` and you are from Fes, do not "correct" it into Fassi
   usage. If you are unsure whether a form is genuinely northern, say
   so in `notes` (flag `region-mismatch?`) — unsure is a useful answer.
3. **MSA in Darija clothing is a defect.** If a prompt tagged Darija is
   really فصحى with one Darija word (سوف، الذي، لماذا، هل تريد… where
   Darija says غادي، اللي، علاش، واش بغيتي…), flag `msa-not-darija`
   and correct or reject it. This is exactly the mistake we test AI
   models for, so our own items must not contain it.
4. **French–Darija mixing must be natural.** French insertions should
   sit where a Moroccan would actually switch, e.g. `J'ai réservé une
   table, ghadi nt3echaw m3a les amis`. Word-by-word alternation nobody
   would write → correct or reject.
5. **References must be the only defensible answer.** If a comprehension
   prompt can be read two ways, flag `ambiguous` even if one reading
   matches the reference.
6. **Sentiment / dialect-ID labels:** label what the text says, not what
   the author probably meant. Sarcasm items get `reject` unless the
   irony is unmistakable.
7. **When in doubt, write it down.** A short note ("never heard this in
   Oujda", "my grandmother says it, young people don't") helps more than
   a silent guess. Age and register differences are real data.

### Tags and flags

`region_tag` allowed values: `north` (Tangier/Tetouan), `casa_rabat`,
`fes`, `marrakech_agadir` (incl. Souss), `east` (Oujda/Oriental),
`hassaniya` (southern), `general` (pan-Moroccan), `non_moroccan`
(dialect-ID contrasts only).

`register_tag` allowed values: `casual_chat`, `formal`,
`customer_support`, `education`, `neutral`.

Useful flags for `notes` (after `auth=N`): `spelling-variant-ok`,
`region-mismatch`, `register-mismatch`, `msa-not-darija`, `ambiguous`,
`offensive/stereotyped`.

### The tasks in your file (one line each)

`register_fidelity_arabizi` — Arabizi prompt; a model should reply in
Arabizi Darija. Judge whether the prompt is natural Arabizi.
`register_fidelity_fr_darija` — French–Darija mix; judge whether the
mix is natural. `msa_fallback_probe` — Arabic-script Darija prompt;
judge it is really Darija, not MSA. `arabizi_comprehension` — passage +
question; check prompt and answer. `arabizi_generation` — instruction
to write something; judge the instruction is clear and natural.
`code_switch` — mixed-language comprehension/production; judge the mix
and the answer. `regional` — word/expression from one region; see
above. `mt_en_darija` / `mt_darija_en` — translation; check both sides.
`sentiment` — positive/negative/neutral label. `dialect_id` — which
variety is this text (Moroccan/MSA/Egyptian/Levantine/Gulf).
`transliteration` — Arabizi ⇄ Arabic script, same words.

---

## Français

### C'est quoi, ce projet ?

Nous construisons un jeu de test (« eval ») qui mesure à quel point les
modèles d'IA comprennent et écrivent la darija marocaine — en arabizi
(lettres latines, comme les messages WhatsApp), en caractères arabes,
et mélangée au français comme les Marocains écrivent vraiment. Les 170
items de départ ont été écrits par une IA : certains sont faux, pas
naturels, ou de la mauvaise région. **Votre travail : dire lesquels
sonnent comme écrits par un vrai Marocain, corriger ceux qui sont
presque bons, et écarter ceux qui sont faux.** Rien dans ce jeu de test
n'est considéré comme correct tant que des locuteurs natifs comme vous
ne l'ont pas approuvé.

### Concrètement, étape par étape

1. Avant de commencer, tout le panel fait une session de calibration
   ensemble (45–60 minutes, organisée par Aymane) : vous notez 10 items
   d'exemple ensemble et vous vous mettez d'accord sur le sens des
   notes. Ne commencez pas votre fichier avant cette session.
2. Ouvrez votre `reviewer_X.csv` dans Excel, LibreOffice ou Google
   Sheets. Le texte en caractères arabes doit s'afficher correctement ;
   s'il apparaît en symboles bizarres, prévenez Aymane avant tout.
3. Pour chacune de vos 85 lignes, lisez `prompt` (la question/le
   message de test) et `expected_reference` (la réponse/étiquette de
   départ, plus ce que l'item teste). Remplissez ensuite :
   - `verdict` : exactement `accept`, `correct` ou `reject` (ces mots
     anglais, en minuscules, quelle que soit la langue de ce guide) ;
   - `corrected_text` : seulement si nécessaire — voir les règles ;
   - `region_tag` et `register_tag` : pré-remplis ; laissez-les s'ils
     sont justes, changez-les s'ils sont faux (valeurs ci-dessous) ;
   - `notes` : commencez par votre note d'authenticité `auth=1` à
     `auth=5` pour le prompt, puis les drapeaux ou explications.
4. Ne modifiez pas les colonnes `item_id`, `task` et `prompt`. Si le
   prompt doit être corrigé, écrivez la version corrigée dans
   `corrected_text`.
5. Enregistrez le fichier en CSV (UTF-8), gardez le même nom de fichier,
   et renvoyez-le à Aymane.

### Temps, rémunération, points pratiques

- **Temps :** la plupart des items prennent 1–2 minutes ; les items
  régionaux et code-switch prennent 2–4 minutes. Vos 85 items devraient
  prendre environ **2 à 3,5 heures au total**, plus la session de
  calibration. Faites-le en 2–3 fois ; un relecteur fatigué n'entend
  plus ce qui sonne faux. Chronométrez vos 10 premiers items : s'ils
  prennent beaucoup plus que ~2 minutes chacun, dites-le à Aymane.
- **Rémunération et délais :** ce guide ne les fixe pas. C'est ce que
  vous avez convenu séparément avec Aymane qui compte. Si rien n'a été
  convenu, demandez-lui avant de commencer — ne supposez rien.
- **Travaillez seul.** Ne discutez pas des items avec les autres
  relecteurs avant que tout le monde ait fini, et ne regardez pas le
  fichier de quelqu'un d'autre. Deux avis indépendants valent mieux
  qu'un avis partagé.
- **Ne collez pas les items dans ChatGPT ou un autre outil d'IA**, et ne
  partagez pas votre fichier. Ce sont des items de test ; s'ils fuient
  dans les données d'entraînement d'une IA, le test ne mesure plus rien.
- Vos jugements pourront être publiés dans un jeu de test ouvert. Vous
  serez crédité par votre nom ou par un pseudonyme — à vous de choisir,
  dites-le à Aymane — et vous pouvez retirer vos annotations avant le
  gel (« freeze ») du jeu.

### Les trois verdicts, avec exemples

*(Exemples inventés pour ce guide.)*

- **`accept`** — le prompt est de la darija naturelle (bonne écriture,
  bon registre, bonne région) et la référence/étiquette est juste.
  Exemple : prompt `Salam, kif dayr? Labas 3lik? Chno ghadi dir had l
  weekend?` étiqueté arabizi familier → `accept`, `auth=5`.
- **`correct`** — l'idée est bonne mais quelque chose cloche : un mot,
  l'orthographe, la région, la référence. Écrivez la version corrigée
  complète dans `corrected_text` et dites ce que vous avez changé dans
  `notes`. Exemple : prompt `سوف أذهب إلى السوق غدا، واش بغيتي تجي؟`
  étiqueté darija. En réalité c'est surtout de l'arabe standard (فصحى)
  avec une phrase en darija → `correct`, `corrected_text` =
  `غادي نمشي للسوق غدا، واش بغيتي تجي معايا؟`, notes :
  `auth=2, msa-not-darija`.
- **`reject`** — pas naturel, mauvaise région/registre, ambigu (deux
  lectures défendables), ou impossible à corriger. Les items rejetés
  sortent du jeu. Exemple : un item `regional` parle d'un mot que vous
  n'avez jamais entendu dans cette région, et vous ne pouvez pas écrire
  une phrase naturelle avec → `reject`, notes : `auth=1, jamais entendu
  dans ma région`. C'est une information précieuse, pas un échec.

### Quoi écrire dans `corrected_text`

- Verdict `correct`, prompt faux : le **prompt corrigé en entier**
  (pas seulement le mot changé).
- Seule la référence/étiquette est fausse : `REFERENCE: <référence corrigée>`.
- Les deux sont faux : `PROMPT: <prompt corrigé> | REFERENCE: <référence corrigée>`.
- **Items `regional` :** écrivez toujours dans `corrected_text` ce que
  le mot ou l'expression signifie **et une phrase d'exemple naturelle**,
  même si votre verdict est `accept` — ce sens manque actuellement et
  vous en êtes la source. `accept` = « oui, on dit vraiment ça dans la
  région indiquée » ; `correct` = « mot réel, mais mauvaise région /
  registre / orthographe — voici la bonne » ; `reject` = « pas utilisé
  là-bas, ou jamais entendu ».
- **Traduction sans référence** (`mt_en_darija`) : écrivez votre propre
  traduction en darija dans `corrected_text` ; votre verdict juge si le
  prompt lui-même est clair et juste.
- **Translittération :** si plusieurs orthographes en caractères arabes
  sont acceptables, listez-les dans `corrected_text` séparées par
  ` / ` au lieu d'en imposer une seule.

### « Ça sonne comme un vrai Marocain » — la note d'authenticité

Dans `notes`, commencez par `auth=` suivi d'un chiffre, pour le
**prompt lui-même** :

- **5** — « J'aurais pu écrire ça, ou recevoir ce message. »
- **4** — Comme un natif ; un petit détail qui trahit (mot bizarre,
  habitude d'orthographe inhabituelle).
- **3** — Darija compréhensible, mais effet « traduit » ou scolaire ;
  un Marocain reformulerait.
- **2** — Surtout de l'arabe standard ou du français avec des mots de
  darija parsemés.
- **1** — Pas de la darija, ou incompréhensible.

Jugez le choix des mots, la grammaire, les habitudes d'orthographe, et
l'endroit où les mots français apparaissent : les Marocains passent au
français à des endroits naturels (noms, expressions toutes faites,
propositions entières), pas au hasard mot par mot. Une phrase peut être
grammaticalement correcte et mériter quand même un 2 si aucun Marocain
ne l'écrirait ainsi.

### Les règles les plus importantes

1. **Les variantes d'orthographe ne sont pas des erreurs.** L'arabizi
   n'a pas d'orthographe officielle : `chhal`/`shhal`, `bghit`/`bgheet`,
   avec ou sans chiffres-lettres (3, 7, 9, 5) peuvent tous être
   naturels. Acceptez les variantes ; ne corrigez que l'orthographe
   qu'aucun Marocain n'écrirait.
2. **Jugez la région indiquée, pas votre propre dialecte.** Si un item
   est étiqueté `north` et que vous êtes de Fès, ne le « corrigez » pas
   en usage fassi. Si vous n'êtes pas sûr qu'une forme soit vraiment du
   Nord, dites-le dans `notes` (drapeau `region-mismatch?`) — « pas
   sûr » est une réponse utile.
3. **L'arabe standard déguisé en darija est un défaut.** Si un prompt
   étiqueté darija est en réalité de la فصحى avec un mot de darija
   (سوف، الذي، لماذا، هل تريد… là où la darija dit غادي، اللي، علاش،
   واش بغيتي…), mettez le drapeau `msa-not-darija` et corrigez ou
   rejetez. C'est exactement l'erreur que nous testons chez les modèles
   d'IA ; nos propres items ne doivent pas la contenir.
4. **Le mélange français–darija doit être naturel.** Les insertions en
   français doivent être là où un Marocain changerait vraiment de
   langue, par ex. `J'ai réservé une table, ghadi nt3echaw m3a les
   amis`. Une alternance mot par mot que personne n'écrirait →
   corrigez ou rejetez.
5. **La référence doit être la seule réponse défendable.** Si un prompt
   de compréhension peut se lire de deux façons, drapeau `ambiguous`,
   même si une des lectures correspond à la référence.
6. **Étiquettes sentiment / identification de dialecte :** étiquetez ce
   que le texte dit, pas ce que l'auteur voulait probablement dire.
   Les items sarcastiques → `reject`, sauf si l'ironie est évidente.
7. **En cas de doute, écrivez-le.** Une courte note (« jamais entendu à
   Oujda », « ma grand-mère le dit, les jeunes non ») aide plus qu'une
   devinette silencieuse. Les différences d'âge et de registre sont de
   vraies données.

### Étiquettes et drapeaux

Valeurs de `region_tag` : `north` (Tanger/Tétouan), `casa_rabat`,
`fes`, `marrakech_agadir` (dont Souss), `east` (Oujda/Oriental),
`hassaniya` (Sud), `general` (tout le Maroc), `non_moroccan`
(contrastes d'identification de dialecte seulement).

Valeurs de `register_tag` : `casual_chat`, `formal`,
`customer_support`, `education`, `neutral`.

Drapeaux utiles pour `notes` (après `auth=N`) : `spelling-variant-ok`,
`region-mismatch`, `register-mismatch`, `msa-not-darija`, `ambiguous`,
`offensive/stereotyped`.

### Les tâches dans votre fichier (une ligne chacune)

`register_fidelity_arabizi` — prompt en arabizi ; un modèle devrait
répondre en darija arabizi. Jugez si le prompt est de l'arabizi naturel.
`register_fidelity_fr_darija` — mélange français–darija ; jugez si le
mélange est naturel. `msa_fallback_probe` — prompt en darija caractères
arabes ; vérifiez que c'est vraiment de la darija, pas de l'arabe
standard. `arabizi_comprehension` — texte + question ; vérifiez le
prompt et la réponse. `arabizi_generation` — consigne d'écriture ;
jugez si la consigne est claire et naturelle. `code_switch` —
compréhension/production en langues mélangées ; jugez le mélange et la
réponse. `regional` — mot/expression d'une région ; voir ci-dessus.
`mt_en_darija` / `mt_darija_en` — traduction ; vérifiez les deux côtés.
`sentiment` — étiquette positif/négatif/neutre. `dialect_id` — quelle
variété est-ce (marocain/standard/égyptien/levantin/golfe).
`transliteration` — arabizi ⇄ caractères arabes, mêmes mots.

---

## Darija (Arabizi)

### Chno had l projet?

Kansaybo wa7ed l test ("eval") bach n9iso wach les modèles dyal l IA
kayfhemou w kayktbo Darija l Maghribiya mzyan — b Arabizi (7rouf
latiniya, b7al messages WhatsApp), b 7rouf 3arabiya, w mkhellta m3a
l français b tari9a li kayktbo biha l Magharba bessa7. L 170 items
l lowlin ktebhom wa7ed l IA, ya3ni kaynin li ghaltin, wla ma
tabi3iyinch, wla men minta9a okhra. **L khdma dyalek: tgoul lina
chno li kayban b7al ktebo Maghribi bessa7, tselle7 li 9rib, w
t7eyyed li ghalet.** Walo f had test ma kayt7seb s7i7 7ta ywaff9o
3lih nass li Darija hiya loghthom, b7alek.

### Chno ghadi dir, khotwa b khotwa

1. 9bel ma tbda, l panel kamel ghadi ydir wa7ed l jalsa dyal
   calibration b jama3a (45–60 d9i9a, kaynaddemha Aymane): ghadi
   t9eyymo 10 items dyal l mital b jama3a w ttfe9o 3la chno kay3niw
   n no9at. Ma tbda l fichier dyalek 7ta tsali had l jalsa.
2. 7ell l fichier `reviewer_X.csv` dyalek f Excel, LibreOffice, wla
   Google Sheets. N nass b l 7rouf l 3arabiya khasso yban mzyan; ila
   ban b romoz ghariba, goulha l Aymane 9bel ma dir walo.
3. F koll wa7ed men 85 ster, 9ra `prompt` (s soual/wla l message dyal
   test) w `expected_reference` (l jawab/wla l label l lowel, w chno
   kaytesti had l item). Men be3d 3emmer:
   - `verdict`: ghir wa7da men `accept`, `correct`, `reject` (had
     l kelmat b l anglais, b 7rouf sghar, ayya logha 9riti biha);
   - `corrected_text`: ghir ila khass — chouf l 9awa3id l te7t;
   - `region_tag` w `register_tag`: m3emrin men 9bel; khallihom ila
     s7a7, beddelhom ila ghaltin (l 9iyam l mesmou7a l te7t);
   - `notes`: bda b no9tat l authenticity dyalek `auth=1` 7ta
     `auth=5` 3la l prompt, men be3d ay flags wla cher7.
4. Ma tbeddelch l a3mida `item_id`, `task`, w `prompt`. Ila l prompt
   khasso ytselle7, kteb l version l msell7a f `corrected_text`.
5. Save l fichier b CSV (UTF-8), khalli nefs smiyat l fichier, w
   sayfto l Aymane.

### L wa9t, l khlas, w 7wayj 3amaliya

- **L wa9t:** aghlab l items kayakhdo 1–2 d9aye9; l items dyal
  l minta9a w code-switch kayakhdo 2–4 d9aye9. L 85 items dyalek
  khasshom yakhdo **ta9riban 2 7ta 3.5 sa3at f l majmou3**, zayd
  jalsat l calibration. 9essemha 3la 2–3 jalsat; li 3ya ma kaybe9ach
  ysme3 chno ghalet. 7seb l wa9t dyal awel 10 items: ila khdaw kter
  bzaf men ~2 d9aye9 l wa7ed, goulha l Aymane.
- **L khlas w l ajal:** had d dalil ma kay7eddedhomch. Li ttfe9ti
  3lih m3a Aymane b wa7do howa li kayn. Ila ma ttfe9to 3la walo,
  sowlo 9bel ma tbda — ma tfred walo.
- **Khdem b wa7dek.** Ma tnna9ech l items m3a l reviewers lokhrin 7ta
  ykemmel kollchi, w ma tchoufch l fichier dyal 7ta wa7ed. Jouj arae
  mosta9illin 7sen men raey wa7ed mtcharek.
- **Ma tlessa9ch l items f ChatGPT wla ay outil dyal IA**, w ma
  tcharakch l fichier dyalek. Hadou items dyal test; ila tsserbo l
  data dyal tadrib l IA, test ma ghadi ybe9a y9is walo.
- L a7kam dyalek y9edro ytnechrou f test meftou7. Ghadi ttdeker b
  smiytek wla b smiya mosta3ara — l ikhtiyar dyalek, goulha l
  Aymane — w t9der t7eyyed l annotations dyalek 9bel ma ytjemmed
  ("freeze") test.

### Tlata dyal l verdicts, b amtila

*(L amtila mkhtara3a ghir l had d dalil.)*

- **`accept`** — l prompt Darija tabi3iya (ktaba, register w minta9a
  s7a7 b7al ma mktobin) w reference/label s7i7.
  Mital: prompt `Salam, kif dayr? Labas 3lik? Chno ghadi dir had l
  weekend?` casual Arabizi → `accept`, `auth=5`.
- **`correct`** — l fikra mzyana walakin kayn chi 7aja ghalta: kelma,
  ktaba, minta9a, reference. Kteb l version l msell7a kamla f
  `corrected_text` w goul chno beddelti f `notes`.
  Mital: prompt `سوف أذهب إلى السوق غدا، واش بغيتي تجي؟` mktob Darija.
  F l 7a9i9a aghlabo fos7a m3a jomla wa7da Darija → `correct`,
  `corrected_text` = `غادي نمشي للسوق غدا، واش بغيتي تجي معايا؟`,
  notes: `auth=2, msa-not-darija`.
- **`reject`** — ma tabi3ich, minta9a/register ghalet, 3ndo jouj
  ma3ani momkinin, wla ma ytselle7ch. L items l merfoudin kaykhrjo
  men test. Mital: item `regional` kaysewwel 3la kelma 3emrek
  sma3ti chi wa7ed f dik l minta9a kaygoulha, w ma t9derch tkteb
  biha jomla tabi3iya → `reject`, notes: `auth=1, 3emri sma3tha f
  minta9ti`. Had l ma3louma mohimma, machi fachel mennek.

### Chno tkteb f `corrected_text`

- Verdict `correct`, l prompt ghalet: **l prompt l mselle7 kamel**
  (machi ghir l kelma li tbeddlat).
- Ghir reference/label ghalet: `REFERENCE: <reference l msell7a>`.
- B jouj ghaltin: `PROMPT: <prompt l mselle7> | REFERENCE: <reference l msell7a>`.
- **Items `regional`:** dima kteb f `corrected_text` chno kat3ni
  l kelma wla l 3ibara **w jomla wa7da tabi3iya** katsta3melha, 7ta
  ila l verdict dyalek `accept` — had l ma3na na9es daba w nta howa
  l masdar dyalo. `accept` = "ah, nass f l minta9a l mktoba kaygoulo
  hadi bessa7"; `correct` = "kelma 7a9i9iya, walakin minta9a /
  register / ktaba ghalta — ha s7i7a"; `reject` = "ma katsta3melch
  temma, wla 3emri sma3tha".
- **Tarjama bla reference** (`mt_en_darija`): kteb tarjama dyalek
  b Darija f `corrected_text`; l verdict dyalek kay7kem wach
  l prompt b wa7do wade7 w 3adil.
- **Transliteration:** ila kaynin bezzaf dyal l ktabat b l 7rouf
  l 3arabiya me9boulin, ktebhom f `corrected_text` mfrou9in b ` / `
  bla ma tfred wa7da.

### "Kayban b7al Maghribi bessa7" — no9tat l authenticity

F `notes`, bda b `auth=` w ra9m, 3la **l prompt b wa7do**:

- **5** — "Kont n9der nkteb hadi, wla twesselni had l message."
- **4** — B7al weld l blad; ghir 3alama sgira (kelma ghariba, 3ada
  dyal ktaba ma me3roufach).
- **3** — Darija mfhouma, walakin fiha ri7at tarjama wla l madrassa;
  Maghribi ghadi y3awed ysighha.
- **2** — Aghlabha fos7a wla français m3a kelmat Darija mrouchchin.
- **1** — Machi Darija, wla ma katfhemch.

7kem 3la ikhtiyar l kelmat, l grammar, 3adat l ktaba, w fin kaybanou
kelmat l français: l Magharba kaybeddlo l français f blays tabi3iya
(asmae, 3ibarat jahza, jomal kamlin), machi 3achwai kelma b kelma.
Jomla t9der tkoun s7i7a f grammar w takhod 2 ila 7ta Maghribi ma
ghadi yktebha hakka.

### L 9awa3id li mohimmin kter

1. **Ikhtilaf l ktaba machi ghalat.** Arabizi ma 3ndhach ktaba
   rasmiya: `chhal`/`shhal`, `bghit`/`bgheet`, b wla bla ar9am-7rouf
   (3, 7, 9, 5) kollhom y9edro ykounou tabi3iyin. 9bel l variants;
   selle7 ghir l ktaba li 7ta Maghribi ma ghadi yktebha.
2. **7kem 3la l minta9a l mktoba, machi 3la lahjtek nta.** Ila item
   mktob `north` w nta men Fes, ma "tsell7ouch" l isti3mal Fassi.
   Ila ma met2ekkedch wach chi sigha bessa7 dyal ch-chamal, goulha f
   `notes` (flag `region-mismatch?`) — "ma met2ekkedch" jawab mofid.
3. **L fos7a labsa Darija hiya 3ayb.** Ila prompt mktob Darija howa
   f l 7a9i9a fos7a m3a kelma wa7da Darija (سوف، الذي، لماذا، هل
   تريد… fin Darija katgoul غادي، اللي، علاش، واش بغيتي…), dir flag
   `msa-not-darija` w selle7 wla rfd. Hadi b dabt l ghalta li
   kantestiw biha les modèles dyal IA, donc l items dyalna ma
   khasshomch ykounou fiha.
4. **Khlit français–Darija khasso ykoun tabi3i.** Kelmat l français
   khasshom ykounou fin Maghribi ghadi ybeddel bessa7, b7al
   `J'ai réservé une table, ghadi nt3echaw m3a les amis`. Tebdil
   kelma b kelma li 7ta wa7ed ma ghadi yktebo → selle7 wla rfd.
5. **Reference khassha tkoun l jawab l wa7id l momkin.** Ila prompt
   dyal fehm y9der yt9ra b jouj toro9, dir flag `ambiguous` 7ta ila
   wa7ed l 9iraea katwafe9 reference.
6. **Labels sentiment / dialect_id:** 3ellem chno kaygoul n nass,
   machi chno l katib kan baghi ygoul b l aghlab. Items dyal sokhriya
   → `reject` illa ila sokhriya wad7a bzaf.
7. **Ila chekkiti, ktebha.** Note 9sira ("3emri sma3tha f Oujda",
   "jeddati katgoulha, chabab la") kat3awen kter men takhmin saket.
   Ikhtilafat l 3omr w register data 7a9i9iya.

### Tags w flags

9iyam `region_tag`: `north` (Tanja/Tetouan), `casa_rabat`, `fes`,
`marrakech_agadir` (b Souss), `east` (Oujda/Oriental), `hassaniya`
(l janoub), `general` (l Maghrib kamel), `non_moroccan` (ghir
contrastes dyal dialect_id).

9iyam `register_tag`: `casual_chat`, `formal`, `customer_support`,
`education`, `neutral`.

Flags mofidin l `notes` (men be3d `auth=N`): `spelling-variant-ok`,
`region-mismatch`, `register-mismatch`, `msa-not-darija`, `ambiguous`,
`offensive/stereotyped`.

### L tasks f l fichier dyalek (ster l koll wa7da)

`register_fidelity_arabizi` — prompt Arabizi; modèle khasso yjaweb b
Darija Arabizi. 7kem wach l prompt Arabizi tabi3iya.
`register_fidelity_fr_darija` — khlit français–Darija; 7kem wach
l khlit tabi3i. `msa_fallback_probe` — prompt Darija b 7rouf
3arabiya; t2ekked belli hiya Darija bessa7, machi fos7a.
`arabizi_comprehension` — nass + soual; t2ekked men prompt w jawab.
`arabizi_generation` — ta3lima dyal ktaba; 7kem wach wad7a w tabi3iya.
`code_switch` — fehm/ktaba b loghat mkhellta; 7kem 3la l khlit w
l jawab. `regional` — kelma/3ibara men minta9a wa7da; chouf l fou9.
`mt_en_darija` / `mt_darija_en` — tarjama; t2ekked men jouj jihat.
`sentiment` — label positive/negative/neutral. `dialect_id` — achmen
naw3 hada (Maghribi/fos7a/Masri/Chami/Khaliji). `transliteration` —
Arabizi ⇄ 7rouf 3arabiya, nefs l kelmat.

---

## الدارجة (بالحروف العربية)

### شنو هاد المشروع؟

كنصايبو واحد التيست («eval») باش نقيسو واش الموديلات ديال الذكاء
الاصطناعي كيفهمو وكيكتبو الدارجة المغربية مزيان — بالأرابيزي (حروف
لاتينية، بحال ميساجات واتساب)، بالحروف العربية، ومخلطة مع الفرنسية
بالطريقة لي كيكتبو بيها المغاربة بالصح. الـ170 آيتم اللولين كتبهم
واحد الذكاء الاصطناعي، يعني كاينين لي غالطين، ولا ما طبيعيينش، ولا
من منطقة أخرى. **الخدمة ديالك: تقول لينا شنو لي كيبان بحال كتبو
مغربي بالصح، تصلح لي قريب، وتحيد لي غالط.** والو فهاد التيست ما
كيتحسب صحيح حتى يوافقو عليه ناس الدارجة هي لغتهم، بحالك.

### شنو غادي تدير، خطوة بخطوة

1. قبل ما تبدا، البانل كامل غادي يدير واحد الجلسة ديال calibration
   بالجماعة (45–60 دقيقة، كينظمها أيمن): غادي تقيمو 10 آيتم ديال
   المثال بالجماعة وتتفقو على شنو كيعنيو النقط. ما تبداش الفايل
   ديالك حتى تسالي هاد الجلسة.
2. حل الفايل `reviewer_X.csv` ديالك فـ Excel ولا LibreOffice ولا
   Google Sheets. النص بالحروف العربية خاصو يبان مزيان؛ إلا بان
   برموز غريبة، قولها لأيمن قبل ما تدير والو.
3. فكل واحد من 85 سطر، قرا `prompt` (السؤال ولا الميساج ديال
   التيست) و`expected_reference` (الجواب ولا اللابل اللول، وشنو
   كيتيستي هاد الآيتم). من بعد عمر:
   - `verdict`: غير وحدة من `accept`، `correct`، `reject` (هاد
     الكلمات بالإنجليزية، بحروف صغار، أي لغة قريتي بيها)؛
   - `corrected_text`: غير إلا خاص — شوف القواعد لتحت؛
   - `region_tag` و`register_tag`: معمرين من قبل؛ خليهم إلا صحاح،
     بدلهم إلا غالطين (القيم المسموحة لتحت)؛
   - `notes`: بدا بنقطة authenticity ديالك `auth=1` حتى `auth=5`
     على الـprompt، من بعد أي flags ولا شرح.
4. ما تبدلش الأعمدة `item_id` و`task` و`prompt`. إلا الـprompt خاصو
   يتصلح، كتب النسخة المصلحة فـ`corrected_text`.
5. سجل الفايل بـCSV (UTF-8)، خلي نفس سمية الفايل، وصيفطو لأيمن.

### الوقت، الخلاص، وحاجات عملية

- **الوقت:** أغلب الآيتم كياخدو 1–2 دقايق؛ الآيتم ديال المنطقة
  والـcode-switch كياخدو 2–4 دقايق. الـ85 آيتم ديالك خاصهم ياخدو
  **تقريبا 2 حتى 3.5 سوايع فالمجموع**، زايد جلسة الـcalibration.
  قسمها على 2–3 جلسات؛ لي عيا ما كيبقاش يسمع شنو غالط. حسب الوقت
  ديال أول 10 آيتم: إلا خداو كتر بزاف من ~2 دقايق للواحد، قولها
  لأيمن.
- **الخلاص والآجال:** هاد الدليل ما كيحددهمش. لي اتفقتي عليه مع
  أيمن بوحدو هو لي كاين. إلا ما اتفقتو على والو، سولو قبل ما
  تبدا — ما تفرض والو.
- **خدم بوحدك.** ما تناقشش الآيتم مع الريفيورز الآخرين حتى يكمل
  كلشي، وما تشوفش الفايل ديال حتى واحد. جوج آراء مستقلين حسن من
  رأي واحد متشارك.
- **ما تلصقش الآيتم فـChatGPT ولا أي أداة ذكاء اصطناعي**، وما
  تشاركش الفايل ديالك. هادو آيتم ديال تيست؛ إلا تسربو لبيانات
  تدريب الذكاء الاصطناعي، التيست ما غادي يبقى يقيس والو.
- الأحكام ديالك يقدرو يتنشرو فتيست مفتوح. غادي تتذكر بسميتك ولا
  بسمية مستعارة — الاختيار ديالك، قولها لأيمن — وتقدر تحيد
  الـannotations ديالك قبل ما يتجمد («freeze») التيست.

### ثلاثة ديال الـverdicts، بأمثلة

*(الأمثلة مخترعة غير لهاد الدليل.)*

- **`accept`** — الـprompt دارجة طبيعية (كتابة وregister ومنطقة
  صحاح بحال ما مكتوبين) والـreference/اللابل صحيح.
  مثال: prompt `Salam, kif dayr? Labas 3lik? Chno ghadi dir had l
  weekend?` casual Arabizi ← `accept`، `auth=5`.
- **`correct`** — الفكرة مزيانة ولكن كاين شي حاجة غالطة: كلمة،
  كتابة، منطقة، reference. كتب النسخة المصلحة كاملة
  فـ`corrected_text` وقول شنو بدلتي فـ`notes`.
  مثال: prompt `سوف أذهب إلى السوق غدا، واش بغيتي تجي؟` مكتوب
  دارجة. فالحقيقة أغلبو فصحى مع جملة وحدة دارجة ← `correct`،
  `corrected_text` = `غادي نمشي للسوق غدا، واش بغيتي تجي معايا؟`،
  notes: `auth=2, msa-not-darija`.
- **`reject`** — ما طبيعيش، منطقة/register غالط، عندو جوج معاني
  ممكنين، ولا ما يتصلحش. الآيتم المرفوضين كيخرجو من التيست.
  مثال: آيتم `regional` كيسول على كلمة عمرك سمعتي شي واحد فديك
  المنطقة كيقولها، وما تقدرش تكتب بيها جملة طبيعية ← `reject`،
  notes: `auth=1, عمرني سمعتها فمنطقتي`. هاد المعلومة مهمة، ماشي
  فشل منك.

### شنو تكتب فـ`corrected_text`

- Verdict `correct`، الـprompt غالط: **الـprompt المصلح كامل**
  (ماشي غير الكلمة لي تبدلات).
- غير الـreference/اللابل غالط: `REFERENCE: <الـreference المصلحة>`.
- بجوج غالطين: `PROMPT: <الـprompt المصلح> | REFERENCE: <الـreference المصلحة>`.
- **آيتم `regional`:** ديما كتب فـ`corrected_text` شنو كتعني الكلمة
  ولا العبارة **وجملة وحدة طبيعية** كتستعملها، حتى إلا الـverdict
  ديالك `accept` — هاد المعنى ناقص دابا ونتا هو المصدر ديالو.
  `accept` = "آه، الناس فالمنطقة المكتوبة كيقولو هادي بالصح"؛
  `correct` = "كلمة حقيقية، ولكن منطقة / register / كتابة غالطة —
  ها الصحيحة"؛ `reject` = "ما كتستعملش تما، ولا عمرني سمعتها".
- **ترجمة بلا reference** (`mt_en_darija`): كتب الترجمة ديالك
  بالدارجة فـ`corrected_text`؛ الـverdict ديالك كيحكم واش الـprompt
  بوحدو واضح وعادل.
- **Transliteration:** إلا كاينين بزاف ديال الكتابات بالحروف
  العربية مقبولين، كتبهم فـ`corrected_text` مفروقين بـ` / ` بلا ما
  تفرض وحدة.

### "كيبان بحال مغربي بالصح" — نقطة الـauthenticity

فـ`notes`، بدا بـ`auth=` ورقم، على **الـprompt بوحدو**:

- **5** — "كنت نقدر نكتب هادي، ولا توصلني هاد الميساج."
- **4** — بحال ولد البلاد؛ غير علامة صغيرة (كلمة غريبة، عادة ديال
  كتابة ما معروفةش).
- **3** — دارجة مفهومة، ولكن فيها ريحة الترجمة ولا المدرسة؛ مغربي
  غادي يعاود يصيغها.
- **2** — أغلبها فصحى ولا فرنسية مع كلمات دارجة مرشوشين.
- **1** — ماشي دارجة، ولا ما كتفهمش.

حكم على اختيار الكلمات، والـgrammar، وعادات الكتابة، وفين كيبانو
كلمات الفرنسية: المغاربة كيبدلو للفرنسية فبلايص طبيعية (أسماء،
عبارات جاهزة، جمل كاملين)، ماشي عشوائي كلمة بكلمة. جملة تقدر تكون
صحيحة فالـgrammar وتاخد 2 إلا حتى مغربي ما غادي يكتبها هكاك.

### القواعد لي مهمين كتر

1. **اختلاف الكتابة ماشي غلط.** الأرابيزي ما عندهاش كتابة رسمية:
   `chhal`/`shhal`، `bghit`/`bgheet`، بـولا بلا أرقام-حروف (3، 7،
   9، 5) كلهم يقدرو يكونو طبيعيين. قبل الـvariants؛ صلح غير
   الكتابة لي حتى مغربي ما غادي يكتبها.
2. **حكم على المنطقة المكتوبة، ماشي على لهجتك نتا.** إلا آيتم
   مكتوب `north` ونتا من فاس، ما "تصلحوش" للاستعمال الفاسي. إلا
   ما متأكدش واش شي صيغة بالصح ديال الشمال، قولها فـ`notes`
   (flag `region-mismatch?`) — "ما متأكدش" جواب مفيد.
3. **الفصحى لابسة دارجة هي عيب.** إلا prompt مكتوب دارجة هو
   فالحقيقة فصحى مع كلمة وحدة دارجة (سوف، الذي، لماذا، هل تريد…
   فين الدارجة كتقول غادي، اللي، علاش، واش بغيتي…)، دير flag
   `msa-not-darija` وصلح ولا ارفض. هادي بالضبط الغلطة لي كنتيستيو
   بيها الموديلات ديال الذكاء الاصطناعي، إذن الآيتم ديالنا ما
   خاصهمش يكونو فيها.
4. **خليط الفرنسية–الدارجة خاصو يكون طبيعي.** كلمات الفرنسية
   خاصهم يكونو فين مغربي غادي يبدل بالصح، بحال
   `J'ai réservé une table, ghadi nt3echaw m3a les amis`. تبديل كلمة
   بكلمة لي حتى واحد ما غادي يكتبو ← صلح ولا ارفض.
5. **الـreference خاصها تكون الجواب الوحيد الممكن.** إلا prompt
   ديال فهم يقدر يتقرا بجوج طرق، دير flag `ambiguous` حتى إلا وحدة
   القراءة كتوافق الـreference.
6. **لابلات sentiment / dialect_id:** علم شنو كيقول النص، ماشي شنو
   الكاتب كان باغي يقول بالأغلب. آيتم السخرية ← `reject` إلا إلا
   السخرية واضحة بزاف.
7. **إلا شكيتي، كتبها.** نوت قصيرة ("عمرني سمعتها فوجدة"، "جداتي
   كتقولها، الشباب لا") كتعاون كتر من تخمين ساكت. اختلافات العمر
   والـregister بيانات حقيقية.

### Tags وflags

قيم `region_tag`: `north` (طنجة/تطوان)، `casa_rabat`، `fes`،
`marrakech_agadir` (بسوس)، `east` (وجدة/الشرق)، `hassaniya`
(الجنوب)، `general` (المغرب كامل)، `non_moroccan` (غير contrasts
ديال dialect_id).

قيم `register_tag`: `casual_chat`، `formal`، `customer_support`،
`education`، `neutral`.

Flags مفيدين لـ`notes` (من بعد `auth=N`): `spelling-variant-ok`،
`region-mismatch`، `register-mismatch`، `msa-not-darija`،
`ambiguous`، `offensive/stereotyped`.

### الـtasks فالفايل ديالك (سطر لكل وحدة)

`register_fidelity_arabizi` — prompt أرابيزي؛ موديل خاصو يجاوب
بدارجة أرابيزي. حكم واش الـprompt أرابيزي طبيعية.
`register_fidelity_fr_darija` — خليط فرنسية–دارجة؛ حكم واش الخليط
طبيعي. `msa_fallback_probe` — prompt دارجة بحروف عربية؛ تأكد بلي هي
دارجة بالصح، ماشي فصحى. `arabizi_comprehension` — نص + سؤال؛ تأكد
من الـprompt والجواب. `arabizi_generation` — تعليمة ديال كتابة؛ حكم
واش واضحة وطبيعية. `code_switch` — فهم/كتابة بلغات مخلطة؛ حكم على
الخليط والجواب. `regional` — كلمة/عبارة من منطقة وحدة؛ شوف لفوق.
`mt_en_darija` / `mt_darija_en` — ترجمة؛ تأكد من جوج جيهات.
`sentiment` — لابل positive/negative/neutral. `dialect_id` — أشمن
نوع هادا (مغربي/فصحى/مصري/شامي/خليجي). `transliteration` —
أرابيزي ⇄ حروف عربية، نفس الكلمات.
