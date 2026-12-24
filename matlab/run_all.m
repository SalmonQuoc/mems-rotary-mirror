% Runs the four simulations and stores the text output in results/log_*.txt.
here = fileparts(mfilename('fullpath')); cd(here); if ~exist('results', 'dir'), mkdir results; end
for s = ["sim1_actuator_fem" "sim2_design_sweeps" "sim3_motion" "sim4_tilt_life"], txt = one(s); fid = fopen("results/log_"+s+".txt", 'w', 'n', 'UTF-8'); fprintf(fid, '%s', txt); fclose(fid); fprintf('%s\n%s\n', s, txt); end
function txt = one(s), txt = evalc(s); end
