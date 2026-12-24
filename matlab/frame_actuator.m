function r = frame_actuator(p, th, tc, tf, F, yoke)
% Plane frame model of one actuator. th, tc, tf: temperature rise of hot arm, cold arm, flexure.
% F: load against the motion at the output [N]. yoke = true adds the 30 x 2 um flexure to the moving bar.
% r.d: output displacement [m]; r.smax: largest stress [Pa] in the hot arm and flexure; r.N: push in the hot arm [N].
if nargin < 6, yoke = false; end
if nargin < 5, F = 0; end
N = zeros(0,2); EL = zeros(0,4);
x1 = p.wh/2; x2 = p.wh+p.g+p.wh/2; x3 = p.wh+p.g+p.wc/2; L = p.L; Lc = p.Lc;
ha = nd(x1, L); fa = nd(x2, L); ht = nd(x1, 0); cc = nd(x3, 0); ce = nd(x3, Lc); fe = nd(x2, Lc);
beam(ha, ht, p.wh, th, 24); beam(ht, cc, 16e-6, tc, 2); beam(cc, ce, p.wc, tc, 8); beam(ce, fe, p.wc, tf, 1); beam(fe, fa, p.wh, tf, 8);
out = cc; fixed = [ha fa]; guide = [];
if yoke, a = nd(2e-6, -8e-6); beam(ht, a, 4e-6, 0, 2); e = nd(34e-6, -8e-6); beam(a, e, 2e-6, 0, 8); out = e; guide = [3*e-1, 3*e]; end
n = size(N,1); K = zeros(3*n); b = zeros(3*n,1); kk = cell(size(EL,1),1);
for i = 1:size(EL,1)
    [k, R, ft] = elem(EL(i,:)); ix = [3*EL(i,1)+(-2:0), 3*EL(i,2)+(-2:0)];
    K(ix,ix) = K(ix,ix)+R'*k*R; b(ix) = b(ix)+R'*ft; kk{i} = {k, R, ft, ix};
end
b(3*out-2) = b(3*out-2)-F; fx = [3*fixed(1)+(-2:0), 3*fixed(2)+(-2:0), guide]; fr = setdiff(1:3*n, fx);
u = zeros(3*n,1); sc = 1./sqrt(diag(K(fr,fr))); u(fr) = sc.*((sc.*K(fr,fr).*sc')\(sc.*b(fr))); r.d = u(3*out-2); s = 0; r.strain = p.al*th;
for i = 1:numel(kk)
    q = kk{i}{1}*kk{i}{2}*u(kk{i}{4})-kk{i}{3}; w = EL(i,3); A = w*p.h; Z = p.h*w^2/6;
    s = max([s, abs(q(1))/A+abs(q(3))/Z, abs(q(4))/A+abs(q(6))/Z]);
end
r.smax = s; q = kk{12}{1}*kk{12}{2}*u(kk{12}{4})-kk{12}{3}; r.N = abs(q(1));
    function m = nd(x, y), N(end+1,:) = [x y]; m = size(N,1); end
    function beam(a, b_, w, dT, m)
        P = N(a,:); Q = N(b_,:); prev = a;
        for j = 1:m, if j == m, c = b_; else, c = nd(P(1)+(Q(1)-P(1))*j/m, P(2)+(Q(2)-P(2))*j/m); end; EL(end+1,:) = [prev c w dT]; prev = c; end
    end
    function [k, R, ft] = elem(e)
        v = N(e(2),:)-N(e(1),:); l = norm(v); c = v(1)/l; sn = v(2)/l; w = e(3); A = w*p.h; J = p.h*w^3/12;
        k1 = p.E*A/l; k2 = 12*p.E*J/l^3; k3 = 6*p.E*J/l^2; k4 = 4*p.E*J/l;
        k = [k1 0 0 -k1 0 0; 0 k2 k3 0 -k2 k3; 0 k3 k4 0 -k3 k4/2; -k1 0 0 k1 0 0; 0 -k2 -k3 0 k2 -k3; 0 k3 k4/2 0 -k3 k4];
        r3 = [c sn 0; -sn c 0; 0 0 1]; R = blkdiag(r3, r3); ft = p.E*A*p.al*e(4)*[-1 0 0 1 0 0]';
    end
end
