function make_p3_top5_states_generation_stacks()
% Figure P3: top 5 states gen mix + NH3 damages

    repoDir  = fileparts(fileparts(fileparts(mfilename('fullpath'))));
    numDir   = fullfile(repoDir, 'results', 'tables');
    outDir   = fullfile(repoDir, 'results', 'figures');
    if ~exist(outDir, 'dir'), mkdir(outDir); end
    outPng   = fullfile(outDir, 'P3_top5_states_generation_stacks_core.png');

    Tg = readtable(fullfile(numDir, 'top5_states_generation_stacks_2050.csv'), 'TextType', 'string', 'VariableNamingRule', 'preserve');
    Ts = readtable(fullfile(numDir, 'state_sensitivity_factors_2050.csv'), 'TextType', 'string');

    states = ["PA", "NJ", "TX", "IL", "FL"];

    catNames = {'Biomass + CCS', 'Coal + CCS', 'Gas NGCC + CCS', ...
                'Gas (no CCS)', 'Nuclear', 'Wind', 'Solar', 'Hydro / Other'};
    G = zeros(numel(states), numel(catNames));

    for i = 1:numel(states)
        st = states(i);
        mSt = Tg.State == st;
        isCCS = string(Tg.CCS) == "True" | string(Tg.CCS) == "true" | string(Tg.CCS) == "1";

        G(i, 1) = sum(Tg.('Generation (TWh)')(mSt & isCCS & Tg.Subsector == "biomass"));
        G(i, 2) = sum(Tg.('Generation (TWh)')(mSt & isCCS & Tg.Subsector == "coal"));
        G(i, 3) = sum(Tg.('Generation (TWh)')(mSt & isCCS & Tg.Subsector == "gas"));
        G(i, 4) = sum(Tg.('Generation (TWh)')(mSt & ~isCCS & Tg.Subsector == "gas"));
        G(i, 5) = sum(Tg.('Generation (TWh)')(mSt & ~isCCS & Tg.Subsector == "nuclear"));
        G(i, 6) = sum(Tg.('Generation (TWh)')(mSt & ~isCCS & Tg.Subsector == "wind"));
        G(i, 7) = sum(Tg.('Generation (TWh)')(mSt & ~isCCS & Tg.Subsector == "solar"));
        G(i, 8) = sum(Tg.('Generation (TWh)')(mSt & ~isCCS & ismember(Tg.Subsector, ["hydro", "coal", "biomass", "geothermal", "refined liquids"])));
    end

    D = zeros(numel(states), 2);
    sensUsdT = zeros(numel(states), 1);
    dmgM     = zeros(numel(states), 1);
    for i = 1:numel(states)
        idx = find(Ts.state == states(i), 1);
        D(i, 1) = Ts.nh3_fossil_dmg_M(idx);
        D(i, 2) = Ts.nh3_bio_dmg_M(idx);
        sensUsdT(i) = Ts.state_sensitivity_usd_per_tonne_nh3(idx);
        dmgM(i)     = Ts.nh3_mcneil_med_dmg_M(idx);
    end

    fig = figure('Visible', 'off', 'Color', 'w', 'Units', 'inches', 'Position', [0.5 0.5 9.6 4.4]);
    try, theme(fig, 'light'); catch, end
    set(fig, 'DefaultAxesFontName', 'Helvetica', 'DefaultTextFontName', 'Helvetica');

    colDark = [31, 41, 55] / 255;

    % Panel A
    ax1 = axes(fig, 'Position', [0.080, 0.135, 0.405, 0.775]);
    hold(ax1, 'on');

    colorsG = [
        13, 148, 136;   % Biomass + CCS
        30,  58,  95;   % Coal + CCS
        217, 119,   6;  % Gas + CCS
        234, 153, 108;  % Gas no CCS
        124,  58, 237;  % Nuclear
        56, 189, 248;   % Wind
        250, 204, 21;   % Solar
        148, 163, 184   % Hydro/Other
    ] / 255;

    hb1 = bar(ax1, 1:5, G, 0.60, 'stacked', 'EdgeColor', 'w', 'LineWidth', 0.5);
    for ci = 1:numel(catNames)
        hb1(ci).FaceColor = colorsG(ci, :);
    end

    totGen = sum(G, 2);
    ccsGen = sum(G(:, 1:3), 2);
    for i = 1:5
        text(ax1, i, totGen(i) + 18, sprintf('%.0f TWh\n(%.0f%% CCS)', totGen(i), 100*ccsGen(i)/totGen(i)), ...
            'HorizontalAlignment', 'center', 'VerticalAlignment', 'bottom', 'FontSize', 9.5, 'FontWeight', 'bold', 'Color', colDark);
    end

    set(ax1, 'XTick', 1:5, 'XTickLabel', states, 'FontSize', 10.5, 'Box', 'off', 'TickDir', 'out');
    ylim(ax1, [0, 990]);
    ylabel(ax1, '2050 Electricity Generation (TWh/yr)', 'FontSize', 11.5, 'FontWeight', 'bold');
    title(ax1, 'A. 2050 Generation Mix (NZ)', 'FontSize', 12.5, 'FontWeight', 'bold', 'Color', colDark);
    legend(ax1, catNames, 'Location', 'northwest', 'Box', 'off', 'FontSize', 9.2, 'NumColumns', 1);
    grid(ax1, 'on'); ax1.GridAlpha = 0.18; ax1.XGrid = 'off';

    % Panel B
    ax2 = axes(fig, 'Position', [0.560, 0.135, 0.420, 0.775]);
    hold(ax2, 'on');

    hb2 = barh(ax2, 5:-1:1, D, 0.58, 'stacked', 'EdgeColor', 'w', 'LineWidth', 0.6);
    hb2(1).FaceColor = [30, 58, 95] / 255;
    hb2(2).FaceColor = [13, 148, 136] / 255;

    totD = sum(D, 2);
    for i = 1:5
        yPos = 6 - i;
        text(ax2, totD(i) + 22, yPos, ...
            sprintf('$%.0fM/yr | $%dk/t', dmgM(i), round(sensUsdT(i)/1000)), ...
            'VerticalAlignment', 'middle', 'FontSize', 9.8, 'FontWeight', 'bold', 'Color', colDark);
    end

    set(ax2, 'YTick', 1:5, 'YTickLabel', flip(states), 'FontSize', 10.5, 'Box', 'off', 'TickDir', 'out');
    ylim(ax2, [-0.35, 5.55]);
    xlim(ax2, [0, 1780]);
    xlabel(ax2, '2050 NH_3 Damages (2011 US$M/yr, MEA Median)', 'FontSize', 11.5, 'FontWeight', 'bold');
    title(ax2, 'B. NH_3 Damages & Intensity ($/t NH_3)', 'FontSize', 12.5, 'FontWeight', 'bold', 'Color', colDark);
    legend(ax2, {'Coal + gas NH_3', 'Biomass NH_3 (coal-PC factor)'}, ...
        'Location', 'southeast', 'Box', 'off', 'FontSize', 9.5);
    grid(ax2, 'on'); ax2.GridAlpha = 0.18; ax2.YGrid = 'off';

    exportgraphics(fig, outPng, 'Resolution', 300);
    close(fig);
    fprintf('Saved %s\n', outPng);
end
