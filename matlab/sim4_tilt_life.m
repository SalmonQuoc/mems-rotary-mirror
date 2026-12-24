% Tilt of the mirror by random sampling, wear life of the hub and the teeth.
p = params(); out = fullfile(fileparts(mfilename('fullpath')), 'results'); if ~exist(out, 'dir'), mkdir(out); end; rng(1); n = 1e6; d = 180/pi;
R = p.R*1e6; lim = d*[2.0/(R-14+48), 0.75/200, 0.25/200, 0.75/200, 1.5/170];      % rocking, hinge, slot, brace sliding, brace leaning
nm = {'wheel rocking', 'mirror hinge', 'tab in slot', 'brace sliding', 'brace leaning'};
U = @() 2*rand(n,1)-1; e = lim(1)*U()+lim(2)*U()+lim(3)*U()+lim(4)*(U()+U())/2+lim(5)*(U()+U())/2;
fprintf('TILT: worst %.2f deg; random play: 95 %% of cases below %.2f deg, %.1f %% below 1 deg\n', sum(lim), prctile(abs(e), 95), 100*mean(abs(e) < 1));
for i = 1:5, fprintf('  %-14s limit %.2f deg\n', nm{i}, lim(i)); end
% wear, Archard model with the constants of Tanner et al. (E22): R_f = 9 s Vc/(2 pi K r F), Vc = (F/s)^1.5
s = 1.2e9; K = [5e-7 1.1e-7]; F = 12.8e-6; fprintf('\nWEAR, F = %.1f uN\n', F*1e6);
for r = [25e-6 15e-6]
    Vc = (F/s)^1.5; N = 9*s*Vc./(2*pi*K*r*F); fprintf('  hub radius %2.0f um: %.1e to %.1e turns = %.1e to %.1e steps\n', r*1e6, N, N*180);
end
f = figure('Visible', 'off', 'Position', [0 0 700 420], 'Color', 'w'); histogram(e, 120, 'Normalization', 'pdf', 'FaceColor', [69 168 154]/255, 'EdgeColor', 'none'); xline([-1 1], '--', {'limit', 'limit'}, 'Color', [215 48 31]/255, 'LineWidth', 1.6); xlim([-1.5 1.5]);
xlabel('tilt from 90° [°]'); ylabel('probability density [1/°]'); set(gca, 'FontName', 'Times New Roman', 'FontSize', 12); title('One million assembled mirrors, play uniformly distributed'); exportgraphics(f, fullfile(out, 'tilt_distribution.png'), 'Resolution', 600);
