% Motion of the wheel from the heating and cooling of the three actuator groups: forward, reverse, highest speed.
% Tooth model: pitch 8 um, flat tip 2.4 um, 1 um of slack each way when pawl and wheel are engaged (assumption).
% A pawl or brake that drops more than (8-2.4)/2 = 2.8 um off centre lands on a tooth tip; the run counts this as a clash.
p = params(); out = fullfile(fileparts(mfilename('fullpath')), 'results'); if ~exist(out, 'dir'), mkdir(out); end
% operating current: 10 um stroke of the moving bar without load
a0 = arm_temperature(p, p.I); fr0 = frame_actuator(p, a0.Th, a0.Tc, a0.Tf); CAL = 16e-6/fr0.d;
Iop = fzero(@(I) bar(p, I, CAL)-10e-6, [2.5e-3 3.5e-3]); a = arm_temperature(p, Iop); r = frame_actuator(p, CAL*a.Th, CAL*a.Tc, CAL*a.Tf, 0, false);
r1 = frame_actuator(p, CAL*a.Th, CAL*a.Tc, CAL*a.Tf, 1e-6, true); k = 1e-6/(10e-6-r1.d);
fprintf('Operating point: %.2f mA, %.2f V, %.1f mW, peak %.0f C in the model, bar stiffness %.2f uN/um per actuator, stress %.0f MPa\n', Iop*1e3, a.V, a.P*1e3, a.Tmax, k, r.smax/1e6);
fprintf('At 3.5 mA the unloaded bar would move %.1f um\n', bar(p, p.I, CAL)*1e6);
% one action per phase (phases 0 to 5)
fwd = struct('D', [2 3 4], 'P', [4 5], 'B', [1 2]);      % 0 pawl in, 1 brake out, 2 push, 3 brake in, 4 pawl out, 5 return
rev = struct('D', [1 2 3], 'P', [0 1], 'B', [3 4]);      % 0 pawl out, 1 advance empty, 2 pawl in, 3 brake out, 4 pull back, 5 brake in
[t, x, th, cl] = run(p, Iop, [ones(1,4) 0 -ones(1,4)], fwd, rev, 10);
fprintf('Forward 4 steps: %.2f deg; after 4 reverse steps: %.2f deg; clashes %d\n', th(find(t < 4.9/p.f, 1, 'last')), th(end), cl);
f = figure('Visible', 'off', 'Position', [0 0 1100 760], 'Color', 'w'); set(f, 'DefaultAxesFontName', 'Times New Roman', 'DefaultAxesFontSize', 12, 'DefaultTextFontName', 'Times New Roman');
nm = {'drive bar [\mum]', 'pawl lift [\mum]', 'brake lift [\mum]'};
col = [215 48 31; 229 138 46; 140 107 177; 59 95 166]/255;      % drive, pusher, brake, wheel
for i = 1:3, subplot(4,1,i); plot(t*1e3, x(i,:), 'Color', col(i,:), 'LineWidth', 1.3); ylabel(nm{i}); grid on; xlim([0 60]); ylim([-1 12]); end
subplot(4,1,1); title('Four steps forward, one pause, four steps back, 150 steps/s'); subplot(4,1,4); plot(t*1e3, th, 'Color', col(4,:), 'LineWidth', 1.6); ylabel('wheel [°]'); xlabel('time [ms]'); grid on; xlim([0 60]); ylim([-1 9]); yticks(0:2:8);
writematrix([t(:)*1e3 th(:)], fullfile(out, 'motion_wheel_angle.csv'));                                        % time [ms], wheel angle [deg]
exportgraphics(f, fullfile(out, 'motion_forward_reverse.png'), 'Resolution', 600);
fprintf('\nSTROKE WINDOW, 12 steps at 150 steps/s (correct: 24 deg)\n');
for S = [5 6 6.5 7 8 9 10 10.5 11 12 12.6]
    [~, ~, a1, c1] = run(p, Iop, ones(1,12), fwd, rev, S); [~, ~, a2, c2] = run(p, Iop, -ones(1,12), fwd, rev, S);
    fprintf('  stroke %4.1f um: forward %6.2f deg, clashes %2d | reverse %6.2f deg, clashes %2d\n', S, a1(end), c1, a2(end), c2);
end
fprintf('\nSTEP RATE, stroke 10 um\n');
for fr = [100 150 200 250 300 350 400 500 600]
    q = p; q.f = fr; [~, ~, a1, c1] = run(q, Iop, ones(1,12), fwd, rev, 10); [~, ~, a2, c2] = run(q, Iop, -ones(1,12), fwd, rev, 10);
    fprintf('  %3d steps/s: forward %6.2f deg, clashes %2d | reverse %6.2f deg, clashes %2d\n', fr, a1(end), c1, a2(end), c2);
end
pw = [3*10 2*3 2*1]/6; fprintf('\nMean power while stepping %.0f mW, energy per step %.2f mJ, peak %.0f mW, holding 0 mW\n', sum(pw)*a.P*1e3, sum(pw)*a.P*1e3/p.f, 13*a.P*1e3);
function d = bar(p, I, CAL), a = arm_temperature(p, I); r = frame_actuator(p, CAL*a.Th, CAL*a.Tc, CAL*a.Tf, 0, true); d = r.d; end
function [t, x, th, clash] = run(p, I, prog, fwd, rev, XD)
    T = numel(prog)/p.f; g = 'DPB'; amp = [XD 6.5 6.5]; a = arm_temperature(p, I); e0 = p.L*a.Th-p.Lc*a.Tc-(p.L-p.Lc)*a.Tf; x = [];
    for i = 1:3, r = arm_temperature(p, I, T, @(t) on(t, prog, fwd, rev, g(i), p.f)); x(i,:) = (p.L*r.Th-p.Lc*r.Tc-(p.L-p.Lc)*r.Tf)/e0*amp(i); end %#ok<AGROW>
    t = r.t; th = zeros(size(t)); w = 0; ref = 0; pin = true; bin = true; slack = 1; tooth = 8; clash = 0;
    for j = 1:numel(t)
        pawl = x(2,j) < 4; brake = x(3,j) < 4;                                    % out of the teeth when lifted by the tooth height
        if pawl && ~pin, c = round((x(1,j)-w)/tooth); ref = c*tooth; clash = clash+(abs(x(1,j)-w-ref) > 2.8); end
        if brake && ~bin, n = round(w/tooth)*tooth; clash = clash+(abs(w-n) > 2.8); w = n; end    % the brake centres the tooth
        pin = pawl; bin = brake; gap = x(1,j)-ref-w;
        if pawl && ~brake && abs(gap) > slack, w = w+gap-sign(gap)*slack; end
        th(j) = w/tooth*2;
    end
end
function y = on(t, prog, fwd, rev, g, f)
    s = min(floor(t*f*(1-1e-12))+1, numel(prog)); k = mod(floor((t*f-(s-1))*6), 6); y = 0;
    if prog(s) > 0, y = any(fwd.(g) == k); elseif prog(s) < 0, y = any(rev.(g) == k); end
end
