function r = arm_temperature(p, I, tEnd, wave)
% Temperature along the folded actuator: hot arm, tip, cold arm, flexure. Heat-loss model of E17.
% r = arm_temperature(p, I)              steady state at current I
% r = arm_temperature(p, I, tEnd, wave)  time response; wave(t) = 0 or 1 switches the current
n = 400; Lt = 2*p.L+p.g; s = linspace(0, Lt, n)'; d = s(2)-s(1);
w = p.wh*ones(n,1); w(s > p.L & s <= p.L+p.g+p.Lc) = p.wc;
hot = s <= p.L; flex = s > p.L+p.g+p.Lc; cold = ~hot & ~flex;
tv = p.tv*ones(n,1); if isfield(p, 'trench'), tv(hot) = tv(hot)+p.trench; end      % extra air gap under the hot arm
S = p.h./w.*(2*tv/p.h+1)+1;                          % shape factor of the heat loss
G = S.*w./(tv/p.kv+p.tn/p.kn);                       % loss to the substrate, W/(m K)
k = p.kp*p.h*(w(1:end-1)+w(2:end))/2/d^2;            % conduction along the arm
A = spdiags([[k;0], -[k;0]-[0;k], [0;k]], -1:1, n, n)-spdiags(G, 0, n, n);
q = p.rho./(w*p.h);                                  % heat per length at 1 A and 20 C, W/m
C = p.den*p.cp*w*p.h; in = 2:n-1;
if nargin < 3
    T = zeros(n,1); T(in) = (A(in,in)+spdiags(I^2*p.xi*q(in), 0, n-2, n-2))\(-I^2*q(in));
    r = pack(T);
else
    dt = 5e-6; N = round(tEnd/dt); T = zeros(n,1); r = struct('t', (1:N)*dt, 'Th', zeros(1,N), 'Tc', zeros(1,N), 'Tf', zeros(1,N));
    E = speye(n-2); Ci = spdiags(1./C(in), 0, n-2, n-2); M{1} = decomposition(E-dt*Ci*A(in,in));
    M{2} = decomposition(E-dt*Ci*(A(in,in)+spdiags(I^2*p.xi*q(in), 0, n-2, n-2)));
    for j = 1:N
        on = wave(j*dt) > 0; T(in) = M{on+1}\(T(in)+on*dt*I^2*q(in)./C(in));
        r.Th(j) = mean(T(hot)); r.Tc(j) = mean(T(cold)); r.Tf(j) = mean(T(flex));
    end
end
    function o = pack(T)
        o.s = s; o.T = T; o.Th = mean(T(hot)); o.Tc = mean(T(cold)); o.Tf = mean(T(flex)); o.Tmax = max(T)+p.Ts;
        o.V = I*sum(q.*(1+p.xi*T))*d; o.P = o.V*I;
    end
end
