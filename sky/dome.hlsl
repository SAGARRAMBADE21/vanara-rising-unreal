// The night sky in one shader: stars, Milky Way, moon, shooting stars and northern lights, all worked out per picture point.
// D: direction seen, T: seconds, Lens: 1 in the picture, 0 in the small copy of the sky that lights the world and shines in the water.
// All lengths of the northern lights are in units of 100 km.
struct Night
{
	float T, Pixel, Lens;

	float3 Chance(int3 Cell) { return float3(Rand3DPCG32(Cell) >> 8) / 16777216.0; }

	float3 Stars(float3 D, float Cells, int Set, float Many)
	{
		float3 A = abs(D); float2 Side; int Face;
		if (A.z >= A.x && A.z >= A.y) { Face = D.z > 0 ? 0 : 1; Side = D.xy / A.z; }
		else if (A.x >= A.y) { Face = D.x > 0 ? 2 : 3; Side = D.yz / A.x; }
		else { Face = D.y > 0 ? 4 : 5; Side = D.xz / A.y; }
		float2 Cell = floor((Side * .5 + .5) * Cells);
		float3 C = Chance(int3(Cell, Face + Set * 8)), E = Chance(int3(Cell, Face + Set * 8 + 64));
		if (E.z > Many) return 0;
		float2 P = ((Cell + .2 + .6 * C.xy) / Cells) * 2 - 1;
		float3 S = Face < 2 ? float3(P, Face == 0 ? 1 : -1) : Face < 4 ? float3(Face == 2 ? 1 : -1, P) : float3(P.x, Face == 4 ? 1 : -1, P.y);
		float Big = pow(C.z, 9), Far = length(D - normalize(S)), Wide = max(Pixel * (.36 + .70 * Big), .00034 + .0008 * Big);
		float Shine = (.03 + .34 * pow(C.z, 5) + 4.5 * Big * C.z * C.z * C.z) * (exp(-pow(Far / Wide, 2)) + .10 * Big * exp(-Far / (Wide * 2.6)));
		float Low = 1 - saturate(D.z), Wave = sin(T * (1.5 + 5 * E.x) + 40 * E.y) * sin(T * (.7 + 2.3 * E.y) + 23 * E.x);      // more air near the horizon: more twinkling
		float3 Tint = E.x < .55 ? lerp(float3(.84, .92, 1.12), 1, E.x / .55) : E.x < .88 ? lerp(1, float3(1.10, .98, .84), (E.x - .55) / .33) : float3(1.18, .90, .70);
		return Shine * Tint * (1 + (.25 + .5 * Low) * Wave);
	}

	float3 Meteor(float3 D, int Which)
	{
		float Every = 7.0 + 4.0 * Which, Turn = T / Every + .37 * Which, When = frac(Turn) * Every;
		float3 C = Chance(int3(int(floor(Turn)), Which, 901)), E = Chance(int3(int(floor(Turn)), Which, 902));
		float Life = .55 + .5 * E.x; When -= E.y * (Every - 2.5);
		if (When < 0 || When > Life + .7) return 0;
		float Around = C.x * 6.2832, High = .26 + .55 * C.y;
		float3 From = float3(cos(Around) * cos(High), sin(Around) * cos(High), sin(High)), Side = normalize(cross(float3(0, 0, 1), From)), Up = cross(From, Side);
		float Fall = (C.z - .5) * 2.4; float3 Way = Side * sin(Fall) - Up * cos(Fall) * .75; Way = normalize(Way + Side * (C.z > .5 ? .35 : -.35));
		float Along = atan2(dot(D, Way), dot(D, From)), Off = abs(dot(D, cross(From, Way))), Head = min(When, Life) * (.38 + .2 * E.z), Tail = .17 + .08 * E.x;
		float Back = (Head - Along) / Tail; if (Back < -.02 || Back > 1 || Off > .02) return 0;
		float Wide = max(Pixel * .8, .0009) * (1.15 - .7 * saturate(Back)), Fade = saturate(When / .12) * (1 - saturate((When - Life) / .7));
		return exp(-pow(Off / Wide, 2)) * pow(1 - saturate(Back), 2.2) * smoothstep(-.02, .01, Back) * Fade * lerp(float3(1.1, 1.15, 1.2), float3(.45, .8, 1.1), saturate(Back * 2)) * 3.2;
	}
};
Night N; N.T = T; N.Lens = Lens;
N.Pixel = clamp(length(fwidth(D)) * .6, .0003, .02);
float3 Sum = 0; float Up = D.z, Clear = smoothstep(-.02, .16, Up);

if (Stars > .001 && Up > -.05)
{
	float Lat = asin(clamp(dot(D, Pole), -1, 1)); float3 Third = cross(Pole, Core);
	float2 Where = float2(atan2(dot(D, Third), dot(D, Core)) / 6.28318 + .5, .5 - Lat / 1.5708);
	float3 River = abs(Lat) < .78 ? Milky.SampleLevel(MilkySampler, Where, max(0, log2(N.Pixel * 326)) + 1.5 * (1 - Lens)).rgb : 0; River *= River;
	float Dust = dot(River, .333);
	float Phi = acos(clamp(dot(D, MoonAt), -1, 1)), Glare = 1 - .75 * MoonOn * exp(-Phi / .16);
	Sum += River * float3(.66, .96, 1.18) * MilkyOn * Glare * Clear * 1.5;
	if (Lens > .5)
	{
		float3 Points = N.Stars(D, 30, 0, .26) * 1.5 + N.Stars(D, 92, 1, .26) * .7 + N.Stars(D, 230, 2, .24 + 1.0 * Dust) * .5;
		Points += N.Meteor(D, 0) + N.Meteor(D, 1);
		Sum += Points * Glare * Clear;
	}
	else Sum += N.Stars(D, 30, 0, .42) * .5 * Clear;
	Sum *= Stars;
}

if (Lights > .001 && Up > 0.0)
{
	float3 Veil = 0; const float Ball = 63.71; float2 Last = 0;
	float Shift = Lens > .5 ? InterleavedGradientNoise(Parameters.SvPosition.xy, View.StateFrameIndexMod8) : .5;
	int Count = int(Steps); float Slow = T * .8;
	for (int i = 0; i < Count; i++)
	{
		float A = (i + Shift) / Count, H = 1.35 * pow(A, 1.35), Next = 1.35 * pow((i + 1 + Shift) / Count, 1.35), Rise = 1 + H, Rise2 = 1 + Next;
		float2 P = D.xy * (sqrt(Ball * Ball * Up * Up + 2 * Ball * Rise + Rise * Rise) - Ball * Up);
		float Stride = length(D.xy) * abs(sqrt(Ball * Ball * Up * Up + 2 * Ball * Rise2 + Rise2 * Rise2) - sqrt(Ball * Ball * Up * Up + 2 * Ball * Rise + Rise * Rise));
		float3 Here = 0;
		for (int k = 0; k < 3; k++)
		{
			float Turn = k == 0 ? .35 : k == 1 ? -.55 : 1.05, Gap = k == 0 ? 3.4 : k == 1 ? 4.6 : 5.8, Go = k == 0 ? 1 : k == 1 ? -.8 : .6;
			float2 Q = float2(P.x * cos(Turn) + P.y * sin(Turn), P.y * cos(Turn) - P.x * sin(Turn)); Q.x += Slow * .010 * Go + k * 7.3;
			float2 Bend = Cloudy.SampleLevel(CloudySampler, Q * .034 + float2(Slow * .0011 * Go, k * .31), 3).rg - .5;
			float Line = .62 * sin(Q.x * .62 + Slow * .040 * Go) + .34 * sin(Q.x * 1.45 - Slow * .061 + k) + .13 * sin(Q.x * 3.7 + Slow * .11 * Go) + Bend.x * 3.2;
			float V = (Q.y - Line) / Gap + k * .31, Row = floor(V + .5), Y = (V - Row) * Gap;
			float4 Rays = Cloudy.SampleLevel(CloudySampler, float2(Q.x * .36 + Row * .37 + Bend.y * .30, Slow * .0060 + k * .21), clamp(log2(Stride * 12), 0, 4));      // rays: stripes along the curtain
			float4 Life = Cloudy.SampleLevel(CloudySampler, float2(Q.x * .016 + Row * .43, Slow * .0021 * (1 + .3 * k) + Row * .19 + k * .27), 2);     // parts of it come and go
			float Thin = .050, Wide = max(Thin, Stride * .36), Fine = Y > 0 ? exp(-Y / (Wide + .10)) : exp(Y / Wide);
			float On = smoothstep(.36, .60, Life.a) * (k == 0 ? 1 : .72), Ray = pow(saturate(Rays.b * 1.9 - .42), 1.7);
			float Top = .16 + .46 * Rays.r * (.4 + Ray), Tall = smoothstep(0, .05, H) * exp(-H / Top);
			Here += (.16 + 2.1 * Ray) * On * Fine * (Thin / Wide * .5 + .5) * Tall * lerp(1, float3(.85, 1.0, 1.10), k * .4);
		}
		float3 Tint = lerp(float3(.50, .42, .40), float3(.20, 1.0, .40), smoothstep(0, .08, H));
		Tint = lerp(Tint, float3(.12, .74, .52), smoothstep(.18, .42, H)); Tint = lerp(Tint, float3(.20, .30, .62), smoothstep(.40, .72, H)); Tint = lerp(Tint, float3(.27, .15, .40), smoothstep(.66, 1.0, H));
		Veil += Here * Tint * (Next - H);
	}
	float Breath = .85 + .15 * sin(T * .21) * sin(T * .13 + 1);
	if (Lens < .5) Veil = lerp(dot(Veil, float3(.3, .6, .1)), Veil, .40) * float3(.92, 1, 1.08);      // the eye sees hardly any colour in light this weak
	Sum += Veil * Lights * Breath * 8.0 * smoothstep(.0, .14, Up) * (Lens > .5 ? 1 : .6);
}

if (MoonOn > .001)
{
	float Phi = acos(clamp(dot(D, MoonAt), -1, 1)), Radius = MoonSize;
	Sum += MoonOn * float3(.55, .70, 1.0) * (.80 * exp(-Phi / .022) + .22 * exp(-Phi / .09) + .055 * exp(-Phi / .36)) * (Lens > .5 ? 1 : .6);
	if (Phi < Radius * 1.06)
	{
		float3 Right = normalize(cross(MoonAt, float3(0, 0, 1))), Top = cross(Right, MoonAt); float2 Q = float2(dot(D, Right), dot(D, Top)) / sin(Radius);
		float4 Rock = Moon.SampleLevel(MoonSampler, float2(Q.x, -Q.y) / 1.04 * .5 + .5, max(0, log2(N.Pixel / Radius * 492)));
		float2 Slope = (Rock.gb - .5) * 1.6; float3 Face = normalize(float3(Q - Slope * 1.3, sqrt(saturate(1 - dot(Q, Q))) + .02));
		float Lit = pow(saturate(dot(Face, normalize(float3(-.42, .34, .84)))), .55);
		float3 Ground = pow(Rock.r, 1.75) * lerp(float3(.93, .97, 1.06), float3(1.05, 1.0, .92), Rock.r);
		Sum = lerp(Sum, Sum * .55 + Ground * Lit * 7.0 * MoonOn * (Lens > .5 ? 1 : .35), Rock.a * smoothstep(-.03, .02, Up));
	}
}
return Sum * Lux;
