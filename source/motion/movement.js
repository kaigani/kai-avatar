// All times in seconds. The view direction is the direction the nose points
// on screen. The eye and shoulder curves are intentionally out of phase.
const rad = Math.PI / 180;
const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
export const duration = 5.2;

function step(t, a, b) {
  const f = clamp((t-a)/(b-a), 0, 1);
  return f*f*f * (10 + f*(6*f - 15));
}

// A continuous turn with a brief look towards the lens and a small
// difference in the timing of the left and right half of the movement.
export function performanceAt(t) {
  const s = (a,b) => step(t,a,b);
  const bump = (a,b,c,d) => s(a,b)-s(c,d);
  const yaw = -90 + .75*s(0,.81) + 82*s(.34,2.26) + 14.10*s(1.27,3.78)
                  + 82.55*s(2.748,4.475) + .60*s(4.075,5.127);
  const shoulder = -25.14 + 22.91*s(.56,2.42) + 4.72*s(1.54,3.82)
                   + 22.65*s(2.902,4.693);
  const dip = 1.94*bump(.37,1.28,1.28,2.202) + 2.24*bump(2.572,3.435,3.435,4.55)
              - .34*s(1.84,2.59) + .31*s(4.366,5.35) + .17*Math.sin(3.62*t+.7);
  const bank = .11 - 1.07*bump(.3,1.495,1.495,2.478) + 1.29*bump(2.46,3.78,3.78,4.88)
               + .21*Math.cos(2.7*t-.45);
  // Catch up to a series of fixation points. Near center, counter-rotate
  // the eyes almost one-for-one with the head for a moment of eye contact.
  const first = 13.8*s(.372,.466) - 6.2*s(.71,1.315) + 6.65*s(1.074,1.15)
              - 5.3*s(1.12,1.69) + 4.21*s(1.527,1.599);
  const camera = clamp(1.2-yaw,-17.5,17.5) + .39*bump(2.322,2.37,2.524,2.576);
  const next = 16.85 - 9.1*s(2.981,3.6) + 5.2*s(3.448,3.517)
              - 12.95*s(3.623,4.489) - .44*bump(4.52,4.598,4.893,4.978);
  const mid = first + (camera-first)*s(1.52,1.78);
  const h = mid + (next-mid)*s(2.696,2.805);
  const v = .38*Math.sin(4.1*t) - dip*.66 + .71*bump(.37,.47,1.16,1.25)
            + .49*bump(2.705,2.822,3.427,3.534);
  const blink = bump(2.604,2.687,2.716,2.865);
  const narrow = .048*bump(.34,.74,1.47,1.845) + .036*bump(3.02,3.47,4.19,4.8);
  const lift = .00112*Math.sin(1.58*t-.23) - .00065*Math.sin(3.6*t+.7);
  // Resting lips ease together as the gaze settles. Do not animate
  // phonemes or alter the relation between the upper and lower teeth.
  const soft = .10 + .27*bump(.32,1.35,1.35,2.37) + .08*s(1.89,2.43)
               + .44*s(2.595,4.29) - .045*s(4.36,5.35);
  const brow = 3.8*bump(.293,.807,.807,1.73) + 2.74*bump(1.609,2.199,2.371,2.729)
              - 1.91*bump(2.558,2.694,2.694,2.891) + 3.46*bump(2.733,3.025,3.254,4.485);
  return {
    yaw, shoulder, dip, bank, lift, soft, brow,
    gazeX: 47.5*Math.sin(h*rad), gazeY: 47.5*Math.sin(v*rad),
    blink: clamp(blink+narrow,0,1),
    // Small shifts of the upper spine from the change of weight.
    lean: .00123*Math.sin(2.31*t-.45) - .00132*bump(.49,1.23,1.23,2.51)
  };
}

// Single, nearly uniform speed for studying the sculpt's silhouette.
export function studyAt(t) {
  const w = .72;
  const a = clamp(t-.247, 0, duration-.51);
  const length = duration-.51;
  const ramp = x => .5*(x-w/Math.PI*Math.sin(Math.PI*x/w));
  const dist = a < w ? ramp(a) : a > length-w ? length-w-ramp(length-a) : a-w/2;
  const yaw = -90 + 180*dist/(length-w);
  return {yaw, shoulder:yaw-1.132*Math.sin(yaw*rad)/rad, dip:0, bank:0, lift:0,soft:0,brow:0,
          gazeX:0, gazeY:0, blink:0, lean:0};
}
