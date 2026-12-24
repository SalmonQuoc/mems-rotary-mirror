% Finite-element check of one actuator (plane stress) with the PDE Toolbox.
% 1) current flow, 2) heat with loss to the substrate, 3) bending. Compared with the frame model.
p = params(); out = fullfile(fileparts(mfilename('fullpath')), 'results'); if ~exist(out, 'dir'), mkdir(out); end
u = 1e-6; L = p.L; Lc = p.Lc; wh = p.wh; g = p.g; wc = p.wc;
x = [0 wh wh wh+g wh+g wh+g+wh wh+g+wh wh+g+wc wh+g+wc 0]; y = [L L 4*u 4*u L L Lc Lc 0 0];   % outline, tip at y = 0
G = decsg([2; numel(x); x'; y'], 'P', 'P'); I = p.I;
m0 = createpde(1); geometryFromEdges(m0, G); ed = @(xm, ym) nearestEdge(m0.Geometry, [xm ym]);
eH = ed(wh/2, L); eF = ed(wh+g+wh/2, L); hmax = 0.8*u;
% current flow
applyBoundaryCondition(m0, 'neumann', 'Edge', eH, 'g', I/(wh*p.h), 'q', 0); applyBoundaryCondition(m0, 'dirichlet', 'Edge', eF, 'u', 0);
specifyCoefficients(m0, 'm', 0, 'd', 0, 'c', 1/p.rho, 'a', 0, 'f', 0); generateMesh(m0, 'Hmax', hmax); rv = solvepde(m0);
% heat: joule heating with rho(T), loss to the substrate with the shape factor of E17
mt = createpde('thermal', 'steadystate'); geometryFromEdges(mt, G); generateMesh(mt, 'Hmax', hmax);
wid = @(x, y) p.wh+(p.wc-p.wh)*(x > wh+g/2 & y < Lc);
loss = @(x, y) (p.h./wid(x,y).*(2*p.tv/p.h+1)+1)/(p.tv/p.kv+p.tn/p.kn)/p.h;                      % W/(m^3 K)
thermalProperties(mt, 'ThermalConductivity', p.kp); internalHeatSource(mt, @(r, s) source(r, s, rv, p, loss));
thermalBC(mt, 'Edge', [eH eF], 'Temperature', p.Ts); thermalIC(mt, 100); rt = solve(mt);
% bending. The plane-stress solver of the toolbox multiplies the thermal load by (1-nu)/(1-2*nu): a free bar grows
% 0.0754 um instead of 0.0540 um in a test at nu = 0.22. CTE is divided by this factor, and the bar test below confirms it.
cte = p.al*(1-2*p.nu)/(1-p.nu); fprintf('Test   : free bar grows %.4f um, exact 0.0540 um\n', bar_test(p, cte));
ms = createpde('structural', 'static-planestress'); geometryFromEdges(ms, G); generateMesh(ms, 'Hmax', hmax);
structuralProperties(ms, 'YoungsModulus', p.E, 'PoissonsRatio', p.nu, 'CTE', cte); ms.ReferenceTemperature = p.Ts;
structuralBC(ms, 'Edge', [eH eF], 'Constraint', 'fixed'); structuralBodyLoad(ms, 'Temperature', rt); rs = solve(ms);
[~, tip] = min(hypot(ms.Mesh.Nodes(1,:)-(wh+g+wc/2), ms.Mesh.Nodes(2,:)));
nd = ms.Mesh.Nodes; far = nd(2,:) < L-3*u;                                                      % leave out the sharp clamped corners
xt = mt.Mesh.Nodes; T = rt.Temperature; h = xt(1,:) < wh & xt(2,:) > 4*u; c = xt(1,:) > wh+g & xt(2,:) < Lc; e = xt(1,:) > wh+g & xt(2,:) > Lc;
fprintf('FEM    : mean rise hot arm %.0f K, cold arm %.0f K, flexure %.0f K\n', mean(T(h))-p.Ts, mean(T(c))-p.Ts, mean(T(e))-p.Ts);
a = arm_temperature(p, I); fprintf('1D     : mean rise hot arm %.0f K, cold arm %.0f K, flexure %.0f K\n', a.Th, a.Tc, a.Tf); fr = frame_actuator(p, a.Th, a.Tc, a.Tf);
fprintf('FEM    : Tmax %.0f C, tip %.2f um, von Mises max %.0f MPa (3 um from the anchors)\n', max(rt.Temperature), rs.Displacement.ux(tip)/u, max(rs.VonMisesStress(far))/1e6);
fprintf('Frame  : Tmax %.0f C, tip %.2f um, stress max %.0f MPa, V %.2f V, P %.1f mW\n', a.Tmax, fr.d/u, fr.smax/1e6, a.V, a.P*1e3);
fprintf('Stress scaled to the measured 16 um stroke: %.0f MPa, strength/stress = %.1f\n', max(rs.VonMisesStress(far))/1e6*16e-6/rs.Displacement.ux(tip), p.strength/max(rs.VonMisesStress(far))*rs.Displacement.ux(tip)/16e-6);
f = figure('Visible', 'off', 'Position', [0 0 1100 520], 'Color', 'w'); sc = 3; P = nd*1e6; Q = P+sc*[rs.Displacement.ux'; rs.Displacement.uy']*1e6;
E = ms.Mesh.Elements(1:3,:)'; Tn = interpolateTemperature(rt, nd(1,:), nd(2,:));
draw(1, P, E, Tn, 'Temperature [°C]', [0 350]); draw(2, Q, E, rs.VonMisesStress/1e6, sprintf('Von Mises stress [MPa], bending drawn x%d', sc), [0 120]);
exportgraphics(f, fullfile(out, 'fem_actuator.png'), 'Resolution', 600);
function draw(k, P, E, c, name, lim)
    subplot(2,1,k); patch('Faces', E, 'Vertices', [240-P(2,:); P(1,:)]', 'FaceVertexCData', c(:), 'FaceColor', 'interp', 'EdgeColor', 'none');
    axis equal; xlim([-5 245]); ylim([-5 50]); if k == 1, colormap(gca, turbo(256)); else, colormap(gca, parula(256)); end; clim(lim); cb = colorbar; if k == 1, cb.Label.String = 'temperature [°C]'; else, cb.Label.String = 'stress [MPa]'; end; title(name); xlabel('distance from the anchors [\mum]'); ylabel('[\mum]');
    set(gca, 'FontName', 'Times New Roman', 'FontSize', 12, 'Box', 'on');
end
function d = bar_test(p, cte)
    m = createpde('structural', 'static-planestress'); geometryFromEdges(m, decsg([3; 4; [0; 100; 100; 0; 0; 0; 10; 10]*1e-6])); generateMesh(m, 'Hmax', 2e-6);
    structuralProperties(m, 'YoungsModulus', p.E, 'PoissonsRatio', p.nu, 'CTE', cte); m.ReferenceTemperature = 20;
    structuralBC(m, 'Edge', nearestEdge(m.Geometry, [0 5e-6]), 'Constraint', 'fixed'); structuralBodyLoad(m, 'Temperature', 220); r = solve(m); d = max(r.Displacement.ux)*1e6;
end
function q = source(r, s, rv, p, loss)
    if isnan(s.u(1)), q = NaN(1, numel(r.x)); return, end
    [vx, vy] = evaluateGradient(rv, r.x, r.y); J2 = (vx.^2+vy.^2)'/p.rho^2; J2(isnan(J2)) = 0;
    q = J2.*p.rho.*(1+p.xi*(s.u-p.Ts))-loss(r.x, r.y).*(s.u-p.Ts);
end
