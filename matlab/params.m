function p = params()
% Design values and material data of the stepping rotary mirror. SI units.
% The source tags (E16, Lec 8-1, ...) are explained in docs/references.md.
p.L = 240e-6; p.Lc = 200e-6; p.wh = 2.5e-6; p.wc = 16e-6; p.g = 2e-6; p.h = 2e-6;   % E16 Fig. 1
p.E = 150e9; p.al = 2.7e-6; p.rho = 1.1e-5; p.xi = 1.3e-3;                           % E17 Table 1, p. 66 (E, al); p. 69 (rho, xi)
p.kp = 30; p.kv = 0.026; p.kn = 2.25; p.tv = 2e-6; p.tn = 0.6e-6; p.Ts = 20;         % E17 Table 1, p. 66; films: E2 p. 34
p.nu = 0.22; p.den = 2300; p.cp = 714;                                               % nu: assumption; Lec 8-3 p. 7; Lec 9-1 p. 3
p.I = 3.5e-3;                                                                        % E16 p. 174
p.strength = 1.56e9;                                                                 % Cronos polysilicon, E24
p.R = 180*8e-6/(2*pi); p.pitch = 8e-6; p.f = 150;                                    % wheel
p.rh = 15e-6; p.mu = 2.8;                                                            % hub hole radius; friction 2.0 + 0.8 without lubricant film, E14 p. 156
end
