# ============================================
# TREASURE HUNT FINAL UNLOCK SCRIPT
# ============================================

# ---- CONFIG ----
CORRECT_LIST = [
    1,2,3
]

OUTPUT_FILE = "victory.html"

# ---- HTML CONTENT (PASTE FULL 676 LINES HERE) ----
VICTORY_HTML = """
<!DOCTYPE html>
<html lang="en">

<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Winner Reveal - Banana Team</title>
    <!-- Fonts: Black Ops One (Hype), Rye (One Piece/Western) -->
    <link href="https://fonts.googleapis.com/css2?family=Pirata+One&family=Rye&family=Black+Ops+One&display=swap"
        rel="stylesheet">

    <style>
        :root {
            --chest-w: 220px;
            --chest-h: 140px;
            --bg-dark: #050510;
            --bg-light: #101a30;
            --gold: #ffcc00;
            --banana-yellow: #ffe135;
            --neon-blue: #00f3ff;
            --neon-red: #ff0055;
        }

        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }

        body {
            background: radial-gradient(circle at center, var(--bg-light) 0%, var(--bg-dark) 100%);
            overflow: hidden;
            height: 100vh;
            width: 100vw;
            font-family: 'Black Ops One', cursive;
            display: flex;
            justify-content: center;
            align-items: center;
            position: relative;
            color: white;
            transition: background 0.1s;
        }

        /* Strobe effect class for countdown */
        body.strobe {
            animation: strobeEffect 0.2s infinite;
        }

        @keyframes strobeEffect {
            0% {
                background: #300000;
            }

            50% {
                background: #000;
            }

            100% {
                background: #300000;
            }
        }

        /* --- SCREEN SHAKE --- */
        body.impact-shake {
            animation: screenShake 0.5s cubic-bezier(.36, .07, .19, .97) both;
        }

        /* --- PARTICLES --- */
        #particleCanvas {
            position: absolute;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            z-index: 1;
        }

        /* --- SCENE --- */
        .scene {
            position: relative;
            z-index: 10;
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            perspective: 1000px;
            width: 100%;
        }

        /* --- START BUTTON --- */
        #startContainer {
            position: absolute;
            top: 60%;
            /* Position below chest */
            left: 50%;
            transform: translate(-50%, -50%);
            z-index: 100;
            transition: opacity 0.5s, transform 0.5s;
        }

        .start-btn {
            background: var(--neon-blue);
            color: #000;
            font-family: 'Black Ops One', cursive;
            font-size: 2rem;
            padding: 20px 60px;
            border: 4px solid white;
            cursor: pointer;
            text-transform: uppercase;
            box-shadow: 0 0 30px var(--neon-blue);
            clip-path: polygon(10% 0, 100% 0, 100% 70%, 90% 100%, 0 100%, 0 30%);
            transition: all 0.2s;
            margin-top: 150px;
            animation: btnPulse 1.5s infinite;
        }

        .start-btn:hover {
            background: white;
            color: var(--neon-blue);
            transform: scale(1.1);
            box-shadow: 0 0 60px var(--neon-blue);
        }

        .start-btn:active {
            transform: scale(0.95);
        }

        @keyframes btnPulse {
            0% {
                transform: scale(1);
                box-shadow: 0 0 30px var(--neon-blue);
            }

            50% {
                transform: scale(1.05);
                box-shadow: 0 0 60px var(--neon-blue);
            }

            100% {
                transform: scale(1);
                box-shadow: 0 0 30px var(--neon-blue);
            }
        }


        /* --- COUNTDOWN OVERLAY --- */
        #hypeOverlay {
            position: absolute;
            top: 50%;
            left: 50%;
            transform: translate(-50%, -50%);
            font-size: 10rem;
            color: rgba(255, 255, 255, 0.1);
            text-shadow: 0 0 30px var(--neon-blue);
            z-index: 50;
            pointer-events: none;
            opacity: 0;
            white-space: nowrap;
            text-transform: uppercase;
        }

        .hype-flash {
            animation: flashText 0.6s ease-out forwards;
        }

        .hype-red {
            color: var(--neon-red) !important;
            text-shadow: 0 0 50px red !important;
            font-size: 14rem !important;
        }

        /* --- CHEST --- */
        .chest-wrapper {
            position: relative;
            width: var(--chest-w);
            height: var(--chest-h);
            margin-top: 50px;
            transition: transform 0.3s;
            animation: floatChest 3s ease-in-out infinite;
            z-index: 20;
        }

        .chest-base {
            width: 100%;
            height: 100%;
            background: linear-gradient(to right, #2d2016, #4a3728, #2d2016);
            border: 5px solid var(--gold);
            border-radius: 0 0 15px 15px;
            position: relative;
            box-shadow: 0 20px 60px rgba(0, 0, 0, 0.9), 0 0 50px rgba(255, 215, 0, 0.2);
            z-index: 5;
        }

        .chest-base::before,
        .chest-base::after {
            content: '';
            position: absolute;
            top: 0;
            bottom: 0;
            width: 30px;
            background: var(--gold);
            border-left: 2px solid #b8860b;
            border-right: 2px solid #b8860b;
        }

        .chest-base::before {
            left: 40px;
        }

        .chest-base::after {
            right: 40px;
        }

        .chest-lid {
            position: absolute;
            top: -60px;
            left: -5px;
            width: calc(100% + 10px);
            height: 70px;
            background: linear-gradient(to bottom, #5c4033, #2d2016);
            border: 5px solid var(--gold);
            border-bottom: none;
            border-radius: 70px 70px 0 0;
            transform-origin: bottom;
            transition: transform 0.3s cubic-bezier(0.4, 0.0, 0.2, 1);
            z-index: 6;
        }

        .chest-lid::before,
        .chest-lid::after {
            content: '';
            position: absolute;
            top: 0;
            bottom: 0;
            width: 30px;
            background: var(--gold);
        }

        .chest-lid::before {
            left: 44px;
        }

        .chest-lid::after {
            right: 44px;
        }

        .lock {
            position: absolute;
            top: 50px;
            left: 50%;
            transform: translateX(-50%);
            width: 40px;
            height: 50px;
            background: var(--gold);
            border: 4px solid #000;
            border-radius: 8px;
            z-index: 10;
        }

        .chest-glow {
            position: absolute;
            top: 0;
            left: 10px;
            width: calc(100% - 20px);
            height: 10px;
            background: white;
            opacity: 0;
            z-index: 4;
            box-shadow: 0 -50px 100px 40px var(--neon-blue);
            transition: opacity 0.2s;
        }

        /* --- WINNER TEXT --- */
        .winner-container {
            position: absolute;
            top: 40%;
            left: 50%;
            transform: translate(-50%, -50%) scale(0);
            text-align: center;
            z-index: 100;
            width: 100%;
            pointer-events: none;
        }

        .winner-text {
            font-size: 4rem;
            color: #fff;
            line-height: 1;
            text-shadow: 0 0 20px var(--neon-blue);
            margin-bottom: 20px;
        }

        .team-name {
            font-family: 'Black Ops One', cursive;
            font-size: 5rem;
            text-transform: uppercase;
            color: var(--banana-yellow);
            -webkit-text-stroke: 4px #000;
            background: linear-gradient(to bottom, #fff7cc 0%, #ffeb3b 50%, #fbc02d 100%);
            background-clip: text;
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            filter: drop-shadow(0 0 30px var(--gold));
            animation: goldPulse 1s infinite alternate;

        }

        @keyframes goldPulse {
            from {
                filter: drop-shadow(0 0 20px var(--gold));
                transform: scale(1);
            }

            to {
                filter: drop-shadow(0 0 60px orange);
                transform: scale(1.05);
            }
        }

        /* --- ANIMATIONS STATES --- */
        .chest-wrapper.thumping {
            animation: thump 0.4s ease-in-out infinite;
        }

        .chest-wrapper.shaking {
            animation: violentShake 0.05s linear infinite;
        }

        .chest-wrapper.opened .chest-lid {
            transform: rotateX(130deg);
            transition: transform 0.1s ease-out;
        }

        .chest-wrapper.opened .lock {
            opacity: 0;
        }

        .chest-wrapper.opened .chest-glow {
            opacity: 1;
            height: 200px;
            top: -100px;
        }

        .winner-container.slam {
            animation: textSlam 0.5s cubic-bezier(0.175, 0.885, 0.32, 1.275) forwards;
        }

        .winner-container.slam .winner-text {
            opacity: 1;
        }

        .winner-container.slam .team-name {
            animation: textSlam 0.5s cubic-bezier(0.175, 0.885, 0.32, 1.275) forwards, goldPulse 1s infinite alternate 0.6s;
        }

        @keyframes textSlam {
            0% {
                transform: translate(-50%, -50%) scale(5);
                opacity: 0;
            }

            60% {
                transform: translate(-50%, -50%) scale(0.8);
                opacity: 1;
            }

            100% {
                transform: translate(-50%, -50%) scale(1);
                opacity: 1;
            }
        }

        @keyframes violentShake {
            0% {
                transform: translate(5px, 5px) rotate(0deg);
            }

            25% {
                transform: translate(-5px, -5px) rotate(-5deg);
            }

            50% {
                transform: translate(5px, -5px) rotate(5deg);
            }

            75% {
                transform: translate(-5px, 5px) rotate(-5deg);
            }

            100% {
                transform: translate(5px, -5px) rotate(0deg);
            }
        }

        @keyframes thump {

            0%,
            100% {
                transform: scale(1);
            }

            50% {
                transform: scale(1.15);
            }
        }

        @keyframes flashText {
            0% {
                transform: translate(-50%, -50%) scale(0.5);
                opacity: 0;
            }

            50% {
                transform: translate(-50%, -50%) scale(1.2);
                opacity: 1;
            }

            100% {
                transform: translate(-50%, -50%) scale(2);
                opacity: 0;
            }
        }

        @keyframes screenShake {

            10%,
            90% {
                transform: translate3d(-10px, 0, 0);
            }

            20%,
            80% {
                transform: translate3d(20px, 0, 0);
            }

            30%,
            50%,
            70% {
                transform: translate3d(-20px, 0, 0);
            }

            40%,
            60% {
                transform: translate3d(20px, 0, 0);
            }
        }

        @keyframes floatChest {

            0%,
            100% {
                transform: translateY(0);
            }

            50% {
                transform: translateY(-20px);
            }
        }

        @keyframes coinExplode {
            0% {
                transform: translate(0, 0) scale(0.5);
                opacity: 1;
            }

            100% {
                transform: translate(var(--tx), var(--ty)) rotate(var(--rot)) scale(1.5);
                opacity: 0;
            }
        }

        /* Responsive */
        @media (max-width: 768px) {
            .winner-text {
                font-size: 2rem;
            }

            .team-name {
                font-size: 3.5rem;
            }

            #hypeOverlay {
                font-size: 5rem;
            }

            .hype-red {
                font-size: 8rem !important;
            }

            :root {
                --chest-w: 160px;
                --chest-h: 110px;
            }

            .start-btn {
                font-size: 1.5rem;
                padding: 15px 40px;
            }
        }
    </style>
</head>

<body>

    <canvas id="particleCanvas"></canvas>

    <!-- Overlay for the countdown -->
    <div id="hypeOverlay">READY?</div>

    <!-- Start Button Container -->
    <div id="startContainer">
        <button class="start-btn" onclick="startSequence()">OPEN CHEST</button>
    </div>

    <div class="scene">
        <!-- The Winner Text Block -->
        <div class="winner-container" id="winnerContainer">
            <div class="winner-text">YOU GUYS WON THIS EVENT</div>
            <div class="team-name">TEAM NAME :<br>🍌 BANANA TEAM 🍌</div>
        </div>

        <div class="chest-wrapper" id="chest">
            <div class="chest-lid"></div>
            <div class="chest-base"></div>
            <div class="lock"></div>
            <div class="chest-glow"></div>
        </div>
    </div>

    <script>
        // --- 1. PARTICLES ---
        const canvas = document.getElementById('particleCanvas');
        const ctx = canvas.getContext('2d');
        canvas.width = window.innerWidth;
        canvas.height = window.innerHeight;

        let particles = [];
        let speedMult = 1;

        class Particle {
            constructor() { this.reset(); }
            reset() {
                this.x = Math.random() * canvas.width;
                this.y = Math.random() * canvas.height;
                this.size = Math.random() * 3 + 1;
                this.speedY = (Math.random() - 0.5) * 2;
                this.speedX = (Math.random() - 0.5) * 2;
                this.color = Math.random() > 0.5 ? '#00f3ff' : '#ffff00';
            }
            update() {
                this.x += this.speedX * speedMult;
                this.y += this.speedY * speedMult;
                if (speedMult > 5) {
                    this.x += (this.x - canvas.width / 2) * 0.1;
                    this.y += (this.y - canvas.height / 2) * 0.1;
                }
                if (this.x < -50 || this.x > canvas.width + 50 || this.y < -50 || this.y > canvas.height + 50) this.reset();
            }
            draw() {
                ctx.beginPath();
                ctx.arc(this.x, this.y, this.size, 0, Math.PI * 2);
                ctx.fillStyle = this.color;
                ctx.fill();
            }
        }
        for (let i = 0; i < 200; i++) particles.push(new Particle());

        function animateCanvas() {
            ctx.fillStyle = 'rgba(5, 5, 16, 0.3)';
            ctx.fillRect(0, 0, canvas.width, canvas.height);
            particles.forEach(p => { p.update(); p.draw(); });
            requestAnimationFrame(animateCanvas);
        }
        animateCanvas();

        // --- 2. HYPE LOGIC ---
        const chest = document.getElementById('chest');
        const hypeText = document.getElementById('hypeOverlay');
        const winnerCont = document.getElementById('winnerContainer');
        const startContainer = document.getElementById('startContainer');

        function startSequence() {
            // 1. Hide Button
            startContainer.style.opacity = '0';
            startContainer.style.pointerEvents = 'none';

            // 2. Start Animation Sequence immediately

            // Start Thumping
            chest.classList.add('thumping');

            // Countdown Sequence: ARE -> YOU -> READY?! -> 3 -> 2 -> 1
            const words = ["ARE", "YOU", "READY?!", "3", "2", "1"];
            let wordIdx = 0;

            const hypeInterval = setInterval(() => {
                if (wordIdx < words.length) {
                    const txt = words[wordIdx];
                    hypeText.innerText = txt;

                    hypeText.className = '';
                    void hypeText.offsetWidth; // Trigger reflow

                    if (["3", "2", "1"].includes(txt)) {
                        hypeText.classList.add('hype-flash', 'hype-red');
                        document.body.classList.add('strobe');
                    } else {
                        hypeText.classList.add('hype-flash');
                        document.body.classList.remove('strobe');
                    }

                    wordIdx++;
                } else {
                    clearInterval(hypeInterval);
                    document.body.classList.remove('strobe');
                }
            }, 700);

            // VIOLENT SHAKE (Timing adjusted to match countdown finish)
            setTimeout(() => {
                chest.classList.remove('thumping');
                chest.classList.add('shaking');
                speedMult = 15;
            }, 4500);

            // EXPLOSION & REVEAL
            setTimeout(() => {
                chest.classList.remove('shaking');
                chest.classList.add('opened');
                document.body.classList.add('impact-shake');
                winnerCont.classList.add('slam');
                spawnConfetti();
                setTimeout(() => { speedMult = 0.5; }, 800);
            }, 5500);
        }

        // --- 3. CONFETTI ---
        function spawnConfetti() {
            const rect = chest.getBoundingClientRect();
            const cx = rect.left + rect.width / 2;
            const cy = rect.top + rect.height / 2;
            const colors = ['#ffe135', '#ffcc00', '#00f3ff', '#ffffff'];

            for (let i = 0; i < 200; i++) {
                const el = document.createElement('div');
                el.style.width = Math.random() * 15 + 5 + 'px';
                el.style.height = Math.random() * 15 + 5 + 'px';
                el.style.background = colors[Math.floor(Math.random() * colors.length)];
                el.style.position = 'absolute';
                el.style.left = cx + 'px';
                el.style.top = cy + 'px';
                el.style.zIndex = 20;

                const angle = Math.random() * Math.PI * 2;
                const velocity = Math.random() * 800 + 200;
                const tx = Math.cos(angle) * velocity + 'px';
                const ty = Math.sin(angle) * velocity + 'px';
                const rot = Math.random() * 720 + 'deg';

                el.style.setProperty('--tx', tx);
                el.style.setProperty('--ty', ty);
                el.style.setProperty('--rot', rot);

                el.style.animation = `coinExplode 1.2s ease-out forwards`;
                document.body.appendChild(el);
            }
        }

        window.addEventListener('resize', () => {
            canvas.width = window.innerWidth;
            canvas.height = window.innerHeight;
        });
    </script>
</body>

</html>
"""

# ============================================
# INPUT HANDLING
# ============================================

print("🏴‍☠️ FINAL TREASURE GATE 🏴‍☠️")
print("Enter the final code as numbers separated by commas")
print("Example: 12,45,78\n")

user_input = input("🔑 Enter code: ").strip()

try:
    user_list = [int(x.strip()) for x in user_input.split(",")]
except ValueError:
    print("\n❌ Invalid input!")
    print("Please enter ONLY numbers separated by commas.")
    exit()

# ============================================
# VALIDATION
# ============================================

if user_list == CORRECT_LIST:
    print("\n✅ Code accepted!")
    print("⚡ Swords clash... Thunder roars...")

    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        file.write(VICTORY_HTML)

    print(f"\n🏆 TREASURE UNLOCKED!")
    print(f"🎉 '{OUTPUT_FILE}' has been created.")
    print("Open it in a browser to witness the victory animation!")

else:
    print("\n❌ Wrong code!")
    print("☠️ The treasure remains sealed.")
