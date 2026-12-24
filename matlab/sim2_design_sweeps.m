% Design sweeps: hot-arm length, trench under the hot arm, number of actuators, tooth pitch.
% The strain is scaled by CAL so that the drawn actuator reaches the measured 16 um at 3.5 mA (E16 p. 174).
p = params(); out = fullfile(fileparts(mfilename('fullpath')), 'results'); if ~exist(out, 'dir'), mkdir(out); end
a0 = arm_temperature(p, p.I); fr0 = frame_actuator(p, a0.Th, a0.Tc, a0.Tf); CAL = 16e-6/fr0.d; u = 1e-6;
fprintf('Scale factor %.2f; frame model without scaling %.2f um\n', CAL, fr0.d/u);
act = @(q, a, F, y) frame_actuator(q, CAL*a.Th, CAL*a.Tc, CAL*a.Tf, F, y);
% 1) length of the actuator, same peak temperature
fprintf('\n1. LENGTH (cold arm 5/6 of the length, same peak temperature)\n   L   I[mA]  V[V]  P[mW]  stroke[um]  force at 8 um in array[uN]  stress[MPa]  push/buckling  bow of cold arm x\n');
Ls = 160:20:360; R1 = zeros(numel(Ls), 6);
for i = 1:numel(Ls)
    q = p; q.L = Ls(i)*u; q.Lc = q.L*5/6; I = fzero(@(I) temp(q, I)-a0.Tmax, [1e-3 5e-3]); a = arm_temperature(q, I);
    r = act(q, a, 0, false); y0 = act(q, a, 0, true); y1 = act(q, a, 1e-6, true); k = 1e-6/(y0.d-y1.d); F8 = k*(y0.d-8*u);
    Pb = 4*pi^2*p.E*p.wh*p.h^3/12/q.L^2;
    R1(i,:) = [Ls(i) a.V a.P*1e3 r.d/u F8/u r.smax/1e6];
    fprintf(' %3d   %.2f   %.2f  %5.1f   %5.1f        %6.2f                     %4.0f          %.2f          %.2f\n', Ls(i), I*1e3, a.V, a.P*1e3, r.d/u, F8/u, r.smax/1e6, r.N/Pb, (Ls(i)/240)^2);
end
% 2) flexure length at L = 240
fprintf('\n2. FLEXURE LENGTH at L = 240 um, 3.5 mA\n'); 
for lf = [20 30 40 50 60 80]
    q = p; q.Lc = q.L-lf*u; a = arm_temperature(q, p.I); r = act(q, a, 0, false); y0 = act(q, a, 0, true); y1 = act(q, a, 1e-6, true); k = 1e-6/(y0.d-y1.d);
    fprintf('  flexure %2d um: stroke %.1f um, force at 8 um %.2f uN, stress %.0f MPa, flexure %.0f C\n', lf, r.d/u, k*(y0.d-8*u)/u, r.smax/1e6, a.Tf+20);
end
% 3) trench
fprintf('\n3. TRENCH under the hot arm, same peak temperature\n depth[um]  I[mA]  P[mW]  stroke[um]  hot-arm time constant[ms]\n'); Ds = [0 2 5 10 20 40]; R3 = zeros(numel(Ds), 4);
for i = 1:numel(Ds)
    q = p; q.trench = Ds(i)*u; I = fzero(@(I) temp(q, I)-a0.Tmax, [0.8e-3 4e-3]); a = arm_temperature(q, I); r = act(q, a, 0, false);
    c = arm_temperature(q, I, 6e-3, @(t) t <= 3e-3); on = c.Th(find(c.t <= 3e-3, 1, 'last')); th = c.t(find(c.t > 3e-3 & c.Th < on*exp(-1), 1))-3e-3;
    R3(i,:) = [Ds(i) a.P*1e3 r.d/u th*1e3]; fprintf('   %2d       %.2f   %5.1f   %5.1f        %.2f\n', Ds(i), I*1e3, a.P*1e3, r.d/u, th*1e3);
end
% 4) number of drive actuators: force left at the teeth after pusher tether, hub friction and weight
F1 = 1.6e-6; tether = 3.2e-6; W = 2.8*7.3e-9; N = 1:20; FF = zeros(3, 20); mus = [0.4 2.0 2.8];        % 1.6 uN: E16 p. 176
for j = 1:3, FF(j,:) = (N*F1-tether)*(1-mus(j)*p.rh/p.R)-W; end
fprintf('\n4. NUMBER OF ACTUATORS: net force at mu = 2.8\n'); fprintf('  N=%2d: %5.1f uN, current %.0f mA, area of the row %.4f mm2\n', [N([3 4 5 6 8 10 12 15 20]); FF(3, [3 4 5 6 8 10 12 15 20])/u; 3.5*N([3 4 5 6 8 10 12 15 20]); 40e-3*0.26*N([3 4 5 6 8 10 12 15 20])]);
% 5) tooth pitch at 180 teeth
fprintf('\n5. TOOTH PITCH, 180 teeth\n'); pt = 5:0.5:12; sm = 12./(pt+2); lm = pt/6; [~, b] = max(min(sm, lm)); fprintf('  best pitch %.1f um, smaller margin %.2f\n', pt(b), min(sm(b), lm(b)));
% 6) weight of each factor: change of stroke, force and peak temperature when one input grows by 10 %
fprintf('\n6. EFFECT OF +10 %% IN ONE INPUT (change in %%: free stroke, bar stiffness, peak temperature rise, power)\n');
nm = {'I','rho','wh','g','L','wc','h','tv','kp','al','E'}; b0 = quantities(p, p.I, act); S = zeros(numel(nm), 4);
for i = 1:numel(nm)
    q = p; I = p.I; if strcmp(nm{i}, 'I'), I = 1.1*I; else, q.(nm{i}) = 1.1*q.(nm{i}); end
    if strcmp(nm{i}, 'L'), q.Lc = 1.1*q.Lc; end
    S(i,:) = 100*(quantities(q, I, act)./b0-1); fprintf('  %-4s %+6.1f %+6.1f %+6.1f %+6.1f\n', nm{i}, S(i,:));
end
writematrix(S, fullfile(out, 'sweep_factors.csv')); writematrix(R1, fullfile(out, 'sweep_length.csv')); writematrix(R3, fullfile(out, 'sweep_trench.csv')); writematrix([N' FF'/u], fullfile(out, 'sweep_number.csv')); 
f = figure('Visible', 'off', 'Position', [0 0 1100 760], 'Color', 'w'); set(f, 'DefaultAxesFontName', 'Times New Roman', 'DefaultAxesFontSize', 12, 'DefaultTextFontName', 'Times New Roman');
B = [59 95 166]/255; H = [215 48 31]/255; T = [69 168 154]/255; O = [229 138 46]/255;          % one colour per curve
subplot(2,2,1); j = R1(:,5) > 0; plot(R1(j,1), R1(j,4), '-o', 'Color', B, 'LineWidth', 1.4); hold on; plot(R1(j,1), R1(j,5), '--s', 'Color', H, 'LineWidth', 1.4); xline(240, 'k:', 'LineWidth', 1.2); grid on; ylim([0 45]); xlabel('arm length [\mum]'); title('(a) Arm length, equal peak temperature'); legend('free stroke [\mum]', 'force at 8 \mum in the array [\muN]', 'drawn: 240 \mum', 'Location', 'northwest');
subplot(2,2,2); plot(R3(:,1), R3(:,2), '-o', 'Color', H, 'LineWidth', 1.4); hold on; plot(R3(:,1), R3(:,4)*20, '--s', 'Color', B, 'LineWidth', 1.4); grid on; xlabel('trench depth [\mum]'); title('(b) Trench under the hot arm, equal temperature'); legend('power [mW]', '20 x time constant [ms]', 'Location', 'east');
subplot(2,2,3); plot(N, FF(1,:)/u, ':', 'Color', T, 'LineWidth', 1.8); hold on; plot(N, FF(2,:)/u, '--', 'Color', O, 'LineWidth', 1.4); plot(N, FF(3,:)/u, '-', 'Color', H, 'LineWidth', 1.4); plot(10, FF(3,10)/u, 'ko', 'MarkerFaceColor', 'k'); yline(0); grid on; xlabel('number of drive actuators'); ylabel('net force [\muN]'); title('(c) Force left at the teeth'); legend('\mu = 0.4', '\mu = 2.0', '\mu = 2.8', 'drawn: 10', 'Location', 'northwest');
subplot(2,2,4); plot(pt, sm, '-', 'Color', B, 'LineWidth', 1.4); hold on; plot(pt, lm, '--', 'Color', O, 'LineWidth', 1.4); plot(8, min(12/10, 8/6), 'ko', 'MarkerFaceColor', 'k'); yline(1); grid on; xlabel('tooth pitch [\mum]'); title('(d) Tooth pitch, 180 teeth'); legend('stroke margin', 'line-width margin', 'drawn: 8 \mum', 'Location', 'north');
exportgraphics(f, fullfile(out, 'design_sweeps.png'), 'Resolution', 600);
function v = quantities(q, I, act), a = arm_temperature(q, I); r = act(q, a, 0, false); y0 = act(q, a, 0, true); y1 = act(q, a, 1e-6, true); v = [r.d, 1/(y0.d-y1.d), a.Tmax-20, a.P]; end
function T = temp(q, I), a = arm_temperature(q, I); T = a.Tmax; if T < 0 || a.Th < 0, T = 1e4; end, end
