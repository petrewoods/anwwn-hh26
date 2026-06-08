// Anwwn Ambient Shader — Ethereal Animal Appearances
// Dark base with occasional recognisable animal silhouettes
// Uniforms: uTime, uCoreIdx (0-5), uCoreColor (rgb), uAudioBass, uIsAnwwn

uniform float uTime;
uniform float uCoreIdx;
uniform vec3  uCoreColor;
uniform float uAudioBass;
uniform float uIsAnwwn;

out vec4 fragColor;

// ─── Maths helpers ────────────────────────────────────────────────────────────

float hash(float n) { return fract(sin(n) * 43758.5453); }
float hash2(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }

vec2 rot(vec2 p, float a) {
    float c = cos(a), s = sin(a);
    return vec2(p.x*c - p.y*s, p.x*s + p.y*c);
}

// Smooth noise
float noise(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    f = f*f*(3.0 - 2.0*f);
    float a = hash2(i), b = hash2(i+vec2(1,0));
    float c2 = hash2(i+vec2(0,1)), d = hash2(i+vec2(1,1));
    return mix(mix(a,b,f.x), mix(c2,d,f.x), f.y);
}

// ─── SDF primitives ───────────────────────────────────────────────────────────

float sdCircle(vec2 p, float r) { return length(p) - r; }

float sdEllipse(vec2 p, vec2 ab) {
    p = abs(p); if (p.x > p.y) { p = p.yx; ab = ab.yx; }
    float l = ab.y*ab.y - ab.x*ab.x;
    float m = ab.x*p.x/l, m2 = m*m;
    float n = ab.y*p.y/l, n2 = n*n;
    float c = (m2+n2-1.0)/3.0;
    float c3 = c*c*c;
    float q = c3 + m2*n2*2.0;
    float d = c3 + m2*n2;
    float g = m + m*n2;
    float co;
    if (d < 0.0) {
        float h = acos(q/c3)/3.0;
        float s2 = cos(h), t2 = sin(h)*sqrt(3.0);
        float rx = sqrt(-c*(s2+t2+2.0)+m2);
        float ry = sqrt(-c*(s2-t2+2.0)+m2);
        co = (ry+sign(l)*rx+abs(g)/(rx*ry)-m)/2.0;
    } else {
        float h = 2.0*m*n*sqrt(d);
        float s2 = sign(q+h)*pow(abs(q+h),1.0/3.0);
        float t2 = sign(q-h)*pow(abs(q-h),1.0/3.0);
        float rx = -(s2+t2)-c*4.0+2.0*m2;
        float ry = (s2-t2)*sqrt(3.0);
        float rm = sqrt(rx*rx+ry*ry);
        co = (ry/sqrt(rm-rx)+2.0*g/rm-m)/2.0;
    }
    vec2 r2 = ab*vec2(co, sqrt(1.0-co*co));
    return length(r2-p) * sign(p.y-r2.y);
}

float sdCapsule(vec2 p, vec2 a, vec2 b, float r) {
    vec2 pa = p-a, ba = b-a;
    float h = clamp(dot(pa,ba)/dot(ba,ba), 0.0, 1.0);
    return length(pa - ba*h) - r;
}

float sdArc(vec2 p, float angle, float r, float thickness) {
    p.x = abs(p.x);
    float k = (angle > 3.14159*0.5) ? dot(p, vec2(sin(angle),cos(angle))) : length(p);
    return sqrt(dot(p,p) + r*r - 2.0*r*k) - thickness;
}

float opU(float a, float b) { return min(a, b); }
float opS(float a, float b, float k) {
    float h = clamp(0.5 + 0.5*(b-a)/k, 0.0, 1.0);
    return mix(b, a, h) - k*h*(1.0-h);
}

// Glow from SDF distance
float glow(float d, float soft, float bright) {
    return bright * exp(-max(d,0.0) / soft);
}

// ─── JACKDAW ─────────────────────────────────────────────────────────────────
// In flight — body, swept wings, forked tail

float sdJackdaw(vec2 p, float t) {
    float flap = sin(t * 25.0) * 0.22; // wing beat

    // Body — elongated
    float body = sdEllipse(p, vec2(0.055, 0.017));
    // Head — small circle forward
    float head = sdCircle(p - vec2(0.062, 0.006), 0.014);

    // Wings — two swept ellipses that rotate with flap
    vec2 lw = rot(p - vec2(-0.01, 0.0), flap);
    float lwing = sdEllipse(lw - vec2(-0.065, 0.0), vec2(0.065, 0.013));
    vec2 rw = rot(p - vec2(-0.01, 0.0), -flap);
    float rwing = sdEllipse(rw - vec2(-0.065, 0.0), vec2(0.065, 0.013));

    // Forked tail
    float tail1 = sdCapsule(p, vec2(-0.055,0.0), vec2(-0.092, 0.018), 0.006);
    float tail2 = sdCapsule(p, vec2(-0.055,0.0), vec2(-0.092,-0.018), 0.006);

    float bird = opS(opU(body, head), 0.0, 0.015);
    bird = opU(bird, opS(lwing, rwing, 0.0));
    bird = opU(bird, opU(tail1, tail2));
    return bird;
}

// ─── GOOSE ───────────────────────────────────────────────────────────────────
// Flying — large rounded body, long neck, wide wings

float sdGoose(vec2 p, float t) {
    float flap = sin(t * 18.0) * 0.18;

    // Body — larger oval
    float body = sdEllipse(p, vec2(0.07, 0.028));
    // Neck + head — capsule then small circle
    float neck = sdCapsule(p, vec2(0.055, 0.01), vec2(0.09, 0.035), 0.012);
    float head = sdCircle(p - vec2(0.098, 0.042), 0.016);
    // Beak — small thin wedge
    float beak = sdCapsule(p, vec2(0.106, 0.042), vec2(0.122, 0.044), 0.005);

    // Large swept wings
    vec2 lw = rot(p - vec2(-0.01, 0.0), flap * 0.8);
    float lwing = sdEllipse(lw - vec2(-0.085, 0.0), vec2(0.085, 0.020));
    vec2 rw = rot(p - vec2(-0.01, 0.0), -flap * 0.8);
    float rwing = sdEllipse(rw - vec2(-0.085, 0.0), vec2(0.085, 0.020));

    // Tail
    float tail = sdEllipse(p - vec2(-0.075, 0.0), vec2(0.018, 0.010));

    float bird = opS(opU(opU(body, neck), opU(head, beak)), 0.0, 0.015);
    bird = opU(bird, opU(lwing, rwing));
    bird = opU(bird, tail);
    return bird;
}

// ─── MOTH ────────────────────────────────────────────────────────────────────
// Facing viewer — round body, large forewings, smaller hindwings, antennae

float sdMoth(vec2 p, float t) {
    float flutter = sin(t * 40.0) * 0.06; // subtle flutter

    // Body — thin vertical ellipse
    float body = sdEllipse(p, vec2(0.010, 0.038));
    // Head
    float head = sdCircle(p - vec2(0.0, 0.045), 0.010);

    // Forewings — large rounded triangular shape, angled
    vec2 lfw = rot(p - vec2(0.0, 0.01), flutter);
    float lforewing = sdEllipse(lfw - vec2(-0.052, 0.01), vec2(0.052, 0.030));
    vec2 rfw = rot(p - vec2(0.0, 0.01), -flutter);
    float rforewing = sdEllipse(rfw - vec2( 0.052, 0.01), vec2(0.052, 0.030));

    // Hindwings — smaller, lower
    vec2 lhw = rot(p - vec2(0.0, -0.01), flutter * 1.2);
    float lhindwing = sdEllipse(lhw - vec2(-0.036, -0.018), vec2(0.036, 0.020));
    vec2 rhw = rot(p - vec2(0.0, -0.01), -flutter * 1.2);
    float rhindwing = sdEllipse(rhw - vec2( 0.036, -0.018), vec2(0.036, 0.020));

    // Antennae — thin capsules curving out from head
    float ant1 = sdCapsule(p, vec2(-0.005, 0.048), vec2(-0.030, 0.075), 0.003);
    float ant2 = sdCapsule(p, vec2( 0.005, 0.048), vec2( 0.030, 0.075), 0.003);
    // Club tips
    float tip1 = sdCircle(p - vec2(-0.031, 0.076), 0.005);
    float tip2 = sdCircle(p - vec2( 0.031, 0.076), 0.005);

    float wing = opS(opU(lforewing, rforewing), opU(lhindwing, rhindwing), 0.0);
    float antennae = opU(opU(ant1, ant2), opU(tip1, tip2));
    return opU(opU(opS(body, head, 0.015), wing), antennae);
}

// ─── FOX ─────────────────────────────────────────────────────────────────────
// Side view trotting — body, legs, bushy tail, pointed snout, ears

float sdFox(vec2 p, float t) {
    float trot = sin(t * 20.0) * 0.008; // subtle bounce

    // Body
    float body = sdEllipse(p + vec2(0.0, trot), vec2(0.065, 0.028));
    // Head — forward
    float head = sdCircle(p - vec2(0.068, 0.015 + trot), 0.025);
    // Snout — elongated forward
    float snout = sdEllipse(p - vec2(0.090, 0.005 + trot), vec2(0.022, 0.012));
    // Ears — two pointed triangles
    float ear1 = sdEllipse(rot(p - vec2(0.060, 0.038 + trot), 0.3), vec2(0.008, 0.020));
    float ear2 = sdEllipse(rot(p - vec2(0.075, 0.040 + trot), 0.15), vec2(0.007, 0.018));

    // Bushy tail — large oval trailing behind
    float tail = sdEllipse(p - vec2(-0.085, 0.005 + trot * 0.5), vec2(0.045, 0.025));
    float tailtip = sdEllipse(p - vec2(-0.122, 0.002), vec2(0.018, 0.014));

    // Legs — 4 thin capsules (two visible from side)
    float leg1 = sdCapsule(p, vec2(0.020, -0.020 + trot), vec2(0.015, -0.055 - trot*0.5), 0.007);
    float leg2 = sdCapsule(p, vec2(-0.020, -0.020 - trot), vec2(-0.015, -0.055 + trot*0.5), 0.007);
    float leg3 = sdCapsule(p, vec2(0.045, -0.020 - trot*0.5), vec2(0.040, -0.052), 0.006);
    float leg4 = sdCapsule(p, vec2(-0.040, -0.020 + trot*0.5), vec2(-0.038, -0.050), 0.006);

    float fox = opS(opU(opU(body, head), opU(snout, opU(ear1, ear2))), 0.0, 0.018);
    fox = opU(fox, opS(tail, tailtip, 0.015));
    fox = opU(fox, opU(opU(leg1, leg2), opU(leg3, leg4)));
    return fox;
}

// ─── NEWT / SALAMANDER ───────────────────────────────────────────────────────
// Side view crawling — sinuous body, four legs

float sdNewt(vec2 p, float t) {
    // Sinuous body — series of overlapping circles along a sine curve
    float wiggle = sin(t * 8.0);
    float body = 1e9;
    int N = 12;
    for (int i = 0; i < N; i++) {
        float fi = float(i) / float(N-1);
        float bx = (fi - 0.5) * 0.18;
        float by = sin(fi * 6.28 + wiggle * 1.5) * 0.018;
        float r = 0.018 - fi * 0.004; // tapers toward tail
        body = opU(body, sdCircle(p - vec2(bx, by), r));
    }
    // Head — larger circle at front
    float hby = sin(wiggle * 1.5) * 0.018;
    float head = sdCircle(p - vec2(0.095, hby + 0.004), 0.022);
    // Eye
    float eye = sdCircle(p - vec2(0.104, hby + 0.010), 0.005);

    // Four legs — positioned along body
    float lby0 = sin(0.0 * 6.28 / float(N) + wiggle * 1.5) * 0.018;
    float lby1 = sin(4.0 * 6.28 / float(N) + wiggle * 1.5) * 0.018;
    float legA = sdCapsule(p, vec2(0.055, lby0), vec2(0.048, lby0 - 0.038), 0.007);
    float legB = sdCapsule(p, vec2(0.055, lby0), vec2(0.062, lby0 - 0.038), 0.007);
    float legC = sdCapsule(p, vec2(-0.030, lby1), vec2(-0.040, lby1 - 0.036), 0.006);
    float legD = sdCapsule(p, vec2(-0.030, lby1), vec2(-0.020, lby1 - 0.036), 0.006);

    float newt = opS(opU(body, opU(head, eye)), 0.0, 0.010);
    newt = opU(newt, opU(opU(legA, legB), opU(legC, legD)));
    return newt;
}

// ─── RABBIT ──────────────────────────────────────────────────────────────────
// Side view, alert pose — round body, long ears, short front legs

float sdRabbit(vec2 p, float t) {
    // Body — round
    float body = sdEllipse(p, vec2(0.040, 0.032));
    // Head — smaller circle, slightly forward and up
    float head = sdCircle(p - vec2(0.045, 0.030), 0.026);
    // Ears — two long thin ellipses
    float ear1 = sdEllipse(rot(p - vec2(0.038, 0.062), 0.12), vec2(0.008, 0.038));
    float ear2 = sdEllipse(rot(p - vec2(0.055, 0.068), -0.08), vec2(0.007, 0.035));
    // Eye
    float eye = sdCircle(p - vec2(0.058, 0.034), 0.005);
    // Nose
    float nose = sdCircle(p - vec2(0.072, 0.024), 0.004);
    // Tail — small fluffy circle behind
    float tail = sdCircle(p - vec2(-0.045, -0.005), 0.012);
    // Front legs
    float leg1 = sdCapsule(p, vec2(0.025, -0.025), vec2(0.030, -0.058), 0.009);
    float leg2 = sdCapsule(p, vec2(0.012, -0.028), vec2(0.006, -0.060), 0.008);

    float rab = opS(opU(body, opU(head, opU(ear1, ear2))), 0.0, 0.016);
    rab = opU(rab, opU(opU(eye, nose), opU(tail, opU(leg1, leg2))));
    return rab;
}

// ─── Core colour palette ──────────────────────────────────────────────────────
vec3 coreColour(float idx) {
    if (idx < 0.5) return vec3(0.85, 0.90, 0.95); // goose  — white-silver
    if (idx < 1.5) return vec3(0.55, 0.25, 0.65); // moth   — deep purple
    if (idx < 2.5) return vec3(0.75, 0.55, 0.30); // rabbit — warm ochre
    if (idx < 3.5) return vec3(0.90, 0.45, 0.10); // fox    — amber
    if (idx < 4.5) return vec3(0.15, 0.70, 0.55); // newt   — teal
    return vec3(0.20, 0.25, 0.65);                  // jackdaw — blue
}

// ─── Animal event system ──────────────────────────────────────────────────────
// Period, duration, and path for each animal slot

struct AnimalEvent {
    int   animal;   // 0-5
    float alpha;    // 0-1
    float phase;    // 0-1 through its crossing
    float seed;
};

AnimalEvent getEvent(int slot, float time) {
    AnimalEvent ev;
    // Different periods per slot so they don't all sync
    float periods[6];
    periods[0] = 47.0;  // jackdaw
    periods[1] = 88.0;  // goose
    periods[2] = 63.0;  // moth
    periods[3] = 72.0;  // fox
    periods[4] = 110.0; // newt — rarest, slowest
    periods[5] = 54.0;  // rabbit

    float durations[6];
    durations[0] = 8.0;   // jackdaw — quick
    durations[1] = 11.0;  // goose — sweeping
    durations[2] = 13.0;  // moth — fluttery
    durations[3] = 7.0;   // fox — fast trot
    durations[4] = 22.0;  // newt — slow crawl
    durations[5] = 5.0;   // rabbit — quick dart

    float period = periods[slot];
    float dur    = durations[slot];

    ev.animal = slot;
    ev.seed   = hash(float(slot) * 17.3 + 5.1);

    float t = mod(time + ev.seed * period, period);
    float fade = dur * 0.15; // 15% fade in/out

    if (t < dur) {
        ev.phase = t / dur;
        ev.alpha = smoothstep(0.0, fade/dur, ev.phase) *
                   smoothstep(1.0, 1.0-fade/dur, ev.phase);
        // In Anwwn state, all animals always visible
        if (uIsAnwwn > 0.5) ev.alpha = max(ev.alpha, 0.6);
    } else {
        ev.phase = 0.0;
        ev.alpha = 0.0;
        if (uIsAnwwn > 0.5) {
            // In Anwwn, keep a ghost visible even between events
            ev.phase = 0.5;
            ev.alpha = 0.3;
        }
    }
    return ev;
}

// Get animal SDF at its path position
float animalSDF(int animal, vec2 uv, float phase, float seed, float t) {
    // Each animal has a unique path across the screen
    float sx = hash(seed + 1.0) * 0.3;
    float sy = hash(seed + 2.0) * 0.2 - 0.1;
    float scale = 0.55 + hash(seed + 3.0) * 0.25;

    vec2 localP;

    if (animal == 0) {
        // Jackdaw: arc from left to right across upper portion
        float x = mix(-0.7, 0.7, phase);
        float y = 0.25 + sin(phase * 3.14159) * 0.1 + sy; // slight arc
        vec2 pp = uv - vec2(x, y);
        localP = pp / scale;
        return sdJackdaw(localP, t);

    } else if (animal == 1) {
        // Goose: wide arc from upper left to upper right
        float x = mix(-0.75, 0.75, phase);
        float y = 0.30 + sin(phase * 3.14159) * 0.15 + sy;
        vec2 pp = uv - vec2(x, y);
        localP = pp / scale;
        return sdGoose(localP, t);

    } else if (animal == 2) {
        // Moth: spirals in from right edge toward centre, then drifts out
        float spiral = phase * 6.28319 * 1.5;
        float rad = mix(0.5, 0.1, smoothstep(0.0, 0.6, phase));
        rad = mix(rad, 0.5, smoothstep(0.7, 1.0, phase));
        float x = 0.1 + cos(spiral) * rad;
        float y = 0.0 + sin(spiral) * rad * 0.6 + sy;
        vec2 pp = uv - vec2(x, y);
        localP = pp / (scale * 0.8);
        return sdMoth(localP, t);

    } else if (animal == 3) {
        // Fox: low diagonal trot, left to right
        float x = mix(-0.7, 0.7, phase);
        float y = -0.25 + sy + sin(phase * 6.28) * 0.015; // slight bounce
        vec2 pp = uv - vec2(x, y);
        localP = pp / (scale * 0.75);
        return sdFox(localP, t);

    } else if (animal == 4) {
        // Newt: very slow crawl along bottom
        float x = mix(-0.55, 0.55, phase);
        float y = -0.38 + sy;
        vec2 pp = uv - vec2(x, y);
        localP = pp / (scale * 0.7);
        return sdNewt(localP, t);

    } else {
        // Rabbit: hop pattern — quick, pause, quick (right side)
        float hop = mod(phase * 5.0, 1.0);
        float hopX = floor(phase * 5.0) / 5.0;
        float x = mix(-0.5, 0.5, phase) + sin(hop * 3.14) * 0.05;
        float y = -0.30 + abs(sin(hop * 3.14)) * 0.06 + sy;
        vec2 pp = uv - vec2(x, y);
        localP = pp / (scale * 0.65);
        return sdRabbit(localP, t);
    }
}

// ─── Particle rendering from SDF ─────────────────────────────────────────────
// Makes animals look like drifting dust/embers rather than filled shapes

vec3 renderAnimal(float sdf, vec2 uv, float t, vec3 anCol) {
    // 1. Particle stippling — sparse glowing dots scattered along the outline
    //    Different frequencies give a grainy, particulate texture
    float h1 = hash2(floor(uv * 380.0) + vec2(t * 0.4, 0.0));
    float h2 = hash2(floor(uv * 220.0) + vec2(0.0, t * 0.3));
    float h3 = hash2(floor(uv * 600.0 + t * 5.0));

    // Only place particles in a thin band near the surface
    float band = smoothstep(0.016, 0.0, abs(sdf));       // thin surface band
    float innerBand = smoothstep(0.0, -0.022, sdf);      // slight interior fill
    float particles = band * step(0.72, h1)               // sparse outer dots
                    + innerBand * step(0.88, h2) * 0.6   // sparser interior
                    + band * step(0.94, h3) * 1.4;       // occasional bright sparks

    // 2. Very tight surface glow — only right at the outline
    float surfaceGlow = glow(sdf, 0.003, 0.35);
    // 3. Small soft halo — modest, doesn't bleed far
    float halo = glow(sdf, 0.012, 0.08);

    // Combine — particles dominate, glow is secondary
    vec3 col = anCol * (particles + surfaceGlow);
    col += anCol * halo * 0.5;
    return col;
}

// ─── Main ─────────────────────────────────────────────────────────────────────

void main() {
    vec2 uv  = vUV.st * 2.0 - 1.0;
    uv.x    *= 1920.0 / 1080.0;

    float t = uTime;

    vec3 core = coreColour(uCoreIdx);

    // ── Base: near-black with the tiniest hint of core colour ───────────────
    // Just barely perceptible — the room looks dark, not coloured
    float drift = noise(uv * 2.2 + t * 0.008) * noise(uv * 4.1 - t * 0.012);
    vec3 base = core * drift * 0.012;  // tiny colour whisper

    // Audio: very subtle bass pulse in the core colour
    base += core * uAudioBass * 0.008;

    // In Anwwn state: slightly more visible base glow
    if (uIsAnwwn > 0.5) {
        base += core * 0.025 * (0.5 + 0.5 * sin(t * 1.8));
    }

    // ── Animal events ───────────────────────────────────────────────────────
    vec3 animalCol = vec3(0.0);

    for (int slot = 0; slot < 6; slot++) {
        AnimalEvent ev = getEvent(slot, t);
        if (ev.alpha < 0.001) continue;

        float sdf = animalSDF(ev.animal, uv, ev.phase, ev.seed, t);

        // Each animal uses its own species colour, subtly tinted toward active core
        vec3 anCol = coreColour(float(ev.animal));
        anCol = mix(anCol, core, 0.20);

        // Particle rendering
        vec3 anLight = renderAnimal(sdf, uv, t, anCol);

        // Audio makes particles brighter/more active
        anLight *= 1.0 + uAudioBass * 0.5;

        animalCol += anLight * ev.alpha;
    }

    // ── Vignette — darkens edges so centre reads brighter ───────────────────
    float vign = 1.0 - dot(uv * 0.5, uv * 0.5);
    vign = pow(max(vign, 0.0), 0.7);

    vec3 col = (base + animalCol) * vign;

    // ── Anwwn state: all animals brighter, base pulses ──────────────────────
    if (uIsAnwwn > 0.5) {
        col *= 1.0 + uIsAnwwn * 0.6;
    }

    fragColor = vec4(col, 1.0);
}
