function make_p4_range_weighted_sensitivity()
% Figure P4: range-weighted sensitivity log-log + shares

    repoDir  = fileparts(fileparts(fileparts(mfilename('fullpath'))));
    numCsv   = fullfile(repoDir, 'results', 'tables', 'range_weighted_sensitivity_national_2050.csv');
    outDir   = fullfile(repoDir, 'results', 'figures');
    if ~exist(outDir, 'dir'), mkdir(outDir); end
    outPng   = fullfile(outDir, 'P4_range_weighted_sensitivity_core.png');

    T = readtable(numCsv, 'TextType', 'string');
    Tf = T(T.bracket_mode == "full_post_cmp400" & T.delta_dmg_M > 0, :);
    Tf = sortrows(Tf, 'delta_dmg_M', 'descend');

    W_in = 10.6; H_in = 5.5;
    fig = figure('Visible', 'off', 'Color', 'w', 'Units', 'inches', 'Position', [0.5 0.5 W_in H_in]);
    try, theme(fig, 'light'); catch, end
    set(fig, 'DefaultAxesFontName', 'Helvetica', 'DefaultTextFontName', 'Helvetica');

    colCrimson = [220,  38,  38] / 255; % NH3
    colBlue    = [ 37,  99, 235] / 255; % NOx
    colAmber   = [217, 119,   6] / 255; % PM2.5
    colTeal    = [ 13, 148, 136] / 255; % SO2
    colGray    = [100, 116, 139] / 255;
    colIso     = [180, 188, 198] / 255;
    colDark    = [ 31,  41,  55] / 255;

    polColorMap = containers.Map( ...
        {'NH3', 'NOx', 'PM2.5', 'SO2'}, ...
        {colCrimson, colBlue, colAmber, colTeal});

    techMarkerMap = containers.Map( ...
        {'Biomass conv', 'Gas NGCC', 'Coal PC', 'Biomass IGCC', 'Coal IGCC'}, ...
        {'o', 's', '^', 'd', 'v'});

    % Panel A
    ax1 = axes(fig, 'Position', [0.070, 0.120, 0.430, 0.795]);
    hold(ax1, 'on');
    set(ax1, 'XScale', 'log', 'YScale', 'log');

    xLims = [0.55, 2800];
    yLims = [0.01, 280];
    xlim(ax1, xLims);
    ylim(ax1, yLims);

    isoValsB = [0.01, 0.1, 0.5, 1.0, 5.0];
    xGrid = logspace(log10(xLims(1)), log10(xLims(2)), 400);
    for k = 1:numel(isoValsB)
        cM = isoValsB(k) * 1000.0;
        yIso = cM ./ xGrid;
        inBox = (yIso >= yLims(1)) & (yIso <= yLims(2));
        plot(ax1, xGrid(inBox), yIso(inBox), '--', 'Color', colIso, 'LineWidth', 1.0, 'HandleVisibility', 'off');

        if abs(isoValsB(k) - 0.01) < 1e-6
            xLab = 22.0;
            yLab = cM / xLab;
        elseif abs(isoValsB(k) - 0.1) < 1e-6
            xLab = 0.90;
            yLab = cM / xLab;
        elseif abs(isoValsB(k) - 0.5) < 1e-6
            yLab = 210;
            xLab = cM / yLab;
        elseif abs(isoValsB(k) - 1.0) < 1e-6
            yLab = 140;
            xLab = cM / yLab;
        else
            yLab = 210;
            xLab = cM / yLab;
        end
        if isoValsB(k) >= 1.0
            isoTxt = sprintf('$%.0fB/yr', isoValsB(k));
        else
            isoTxt = sprintf('$%.2gB/yr', isoValsB(k));
        end
        text(ax1, xLab, yLab, isoTxt, 'FontSize', 8.5, 'Color', [0.42 0.46 0.52], ...
            'HorizontalAlignment', 'center', 'VerticalAlignment', 'middle', ...
            'BackgroundColor', [1 1 1 0.88], 'Margin', 1);
    end

    calloutCfg = struct( ...
        'Biomass_conv_NH3',   struct('label', sprintf('Biomass\nNH_3 (28.3%%)'),      'xm', 1.85, 'ym', 2.05, 'ha', 'left',   'va', 'bottom', 'lead', true), ...
        'Gas_NGCC_NH3',       struct('label', sprintf('NGCC\nNH_3 (19.9%%)'),         'xm', 0.92, 'ym', 2.80, 'ha', 'center', 'va', 'bottom', 'lead', true), ...
        'Biomass_conv_PM2_5', struct('label', sprintf('Biomass\nPM_{2.5} (11.3%%)'),  'xm', 0.48, 'ym', 2.20, 'ha', 'right',  'va', 'bottom', 'lead', true), ...
        'Biomass_conv_NOx',   struct('label', sprintf('Biomass\nNO_x (11.9%%)'),      'xm', 1.32, 'ym', 1.08, 'ha', 'left',   'va', 'middle', 'lead', true), ...
        'Coal_PC_NH3',        struct('label', sprintf('Coal PC\nNH_3 (10.2%%)'),       'xm', 2.15, 'ym', 1.35, 'ha', 'left',   'va', 'bottom', 'lead', true), ...
        'Coal_PC_NOx',        struct('label', sprintf('Coal PC\nNO_x (6.8%%)'),        'xm', 1.32, 'ym', 0.48, 'ha', 'left',   'va', 'top',    'lead', true), ...
        'Gas_NGCC_NOx',       struct('label', sprintf('NGCC\nNO_x (4.9%%)'),          'xm', 1.05, 'ym', 0.34, 'ha', 'center', 'va', 'top',    'lead', true), ...
        'Coal_PC_PM2_5',      struct('label', sprintf('Coal PC\nPM_{2.5} (3.7%%)'),    'xm', 0.58, 'ym', 1.80, 'ha', 'right',  'va', 'bottom', 'lead', true), ...
        'Biomass_conv_SO2',   struct('label', sprintf('Biomass\nSO_2 (0.7%%)'),       'xm', 0.52, 'ym', 1.55, 'ha', 'right',  'va', 'bottom', 'lead', true), ...
        'Coal_PC_SO2',        struct('label', sprintf('Coal PC\nSO_2 (0.3%%)'),        'xm', 0.96, 'ym', 0.46, 'ha', 'center', 'va', 'top',    'lead', true), ...
        'Biomass_IGCC_PM2_5', struct('label', sprintf('Bio IGCC\nPM_{2.5} (0.05%%)'), 'xm', 0.78, 'ym', 0.50, 'ha', 'left',   'va', 'top',    'lead', true));

    tStop = 0.80;
    for i = 1:height(Tf)
        key = strrep(strrep(char(Tf.pair_label(i)), ' ', '_'), '.', '_');
        if isfield(calloutCfg, key)
            cfg = calloutCfg.(key);
            if cfg.lead
                xi = Tf.delta_ef_mg_kwh(i);
                yi = Tf.d_dmg_d_ef_M_per_mgkwh(i);
                xEnd = xi * (cfg.xm ^ tStop);
                yEnd = yi * (cfg.ym ^ tStop);
                plot(ax1, [xi, xEnd], [yi, yEnd], '-', 'Color', [0.55 0.58 0.64], 'LineWidth', 0.75, 'HandleVisibility', 'off');
            end
        end
    end

    for i = 1:height(Tf)
        pol = char(Tf.pollutant(i));
        tl  = char(Tf.tech_label(i));
        col = polColorMap(pol);
        mk  = techMarkerMap(tl);
        xi  = Tf.delta_ef_mg_kwh(i);
        yi  = Tf.d_dmg_d_ef_M_per_mgkwh(i);
        sz  = 85;
        if contains(tl, 'IGCC'), sz = 60; end
        scatter(ax1, xi, yi, sz, 'Marker', mk, 'MarkerFaceColor', col, ...
            'MarkerEdgeColor', colDark, 'LineWidth', 0.9, 'HandleVisibility', 'off');
    end

    for i = 1:height(Tf)
        key = strrep(strrep(char(Tf.pair_label(i)), ' ', '_'), '.', '_');
        if isfield(calloutCfg, key)
            cfg = calloutCfg.(key);
            xi = Tf.delta_ef_mg_kwh(i);
            yi = Tf.d_dmg_d_ef_M_per_mgkwh(i);
            xt = xi * cfg.xm;
            yt = yi * cfg.ym;
            text(ax1, xt, yt, cfg.label, 'FontSize', 8.0, 'FontWeight', 'bold', 'Color', colDark, ...
                'HorizontalAlignment', cfg.ha, 'VerticalAlignment', cfg.va, ...
                'BackgroundColor', 'none');
        end
    end

    hLeg = gobjects(10, 1);
    hLeg(1)  = scatter(ax1, NaN, NaN, 65, 'o', 'MarkerFaceColor', colCrimson, 'MarkerEdgeColor', colDark);
    hLeg(2)  = scatter(ax1, NaN, NaN, 65, 'o', 'MarkerFaceColor', colBlue,    'MarkerEdgeColor', colDark);
    hLeg(3)  = scatter(ax1, NaN, NaN, 65, 'o', 'MarkerFaceColor', colAmber,   'MarkerEdgeColor', colDark);
    hLeg(4)  = scatter(ax1, NaN, NaN, 65, 'o', 'MarkerFaceColor', colTeal,    'MarkerEdgeColor', colDark);
    hLeg(5)  = plot(ax1, NaN, NaN, 'LineStyle', 'none', 'Marker', 'none');
    hLeg(6)  = scatter(ax1, NaN, NaN, 60, 'o', 'MarkerFaceColor', [0.85 0.85 0.85], 'MarkerEdgeColor', colDark);
    hLeg(7)  = scatter(ax1, NaN, NaN, 60, 's', 'MarkerFaceColor', [0.85 0.85 0.85], 'MarkerEdgeColor', colDark);
    hLeg(8)  = scatter(ax1, NaN, NaN, 60, '^', 'MarkerFaceColor', [0.85 0.85 0.85], 'MarkerEdgeColor', colDark);
    hLeg(9)  = scatter(ax1, NaN, NaN, 55, 'd', 'MarkerFaceColor', [0.85 0.85 0.85], 'MarkerEdgeColor', colDark);
    hLeg(10) = scatter(ax1, NaN, NaN, 55, 'v', 'MarkerFaceColor', [0.85 0.85 0.85], 'MarkerEdgeColor', colDark);

    legLabels = {'NH_3', 'NO_x', 'PM_{2.5} (total PM)', 'SO_2', '', ...
                 'Conv. Biomass', 'Gas (NGCC)', 'Coal (PC)', 'Biomass IGCC', 'Coal IGCC'};
    legend(ax1, hLeg, legLabels, 'Location', 'southwest', 'NumColumns', 2, ...
        'FontSize', 8.5, 'Box', 'on', 'EdgeColor', [0.82 0.84 0.88], 'Color', [1 1 1 0.93]);

    xlabel(ax1, 'EF Uncertainty Range, \DeltaEF_{p,t} (mg/kWh)', 'FontSize', 11.2, 'FontWeight', 'bold');
    ylabel(ax1, 'Damage Sensitivity, S_{p,t} (2011 US$M/yr per mg/kWh)', 'FontSize', 11.2, 'FontWeight', 'bold');
    title(ax1, 'A. Sensitivity vs. EF Range (Constant-\DeltaD)', 'FontSize', 12.2, 'FontWeight', 'bold', 'Color', colDark);
    set(ax1, 'FontSize', 10.0, 'Box', 'off', 'TickDir', 'out', 'XMinorTick', 'on', 'YMinorTick', 'on');
    grid(ax1, 'on'); ax1.GridAlpha = 0.16; ax1.MinorGridAlpha = 0.06;

    % Panel B
    ax2 = axes(fig, 'Position', [0.640, 0.120, 0.340, 0.795]);
    hold(ax2, 'on');

    topN = 12;
    Ttop = Tf(1:topN, :);
    remShare = sum(Tf.importance_share_pct(topN+1:end));
    remDmgB  = sum(Tf.delta_dmg_B(topN+1:end));

    nBars = topN + 1;
    shares = [Ttop.importance_share_pct; remShare];
    dmgsB  = [Ttop.delta_dmg_B; remDmgB];
    labelsB = cell(nBars, 1);
    barCols = zeros(nBars, 3);

    for i = 1:topN
        pTxt = char(Ttop.pollutant(i));
        pDisp = pTxt;
        if strcmp(pTxt, 'NH3'), pDisp = 'NH_3'; end
        if strcmp(pTxt, 'NOx'), pDisp = 'NO_x'; end
        if strcmp(pTxt, 'SO2'), pDisp = 'SO_2'; end
        if strcmp(pTxt, 'PM2.5'), pDisp = 'PM_{2.5}'; end
        tDisp = char(Ttop.tech_label(i));
        tDisp = strrep(tDisp, 'Biomass conv', 'Conv. Biomass');
        tDisp = strrep(tDisp, 'Gas NGCC', 'Gas (NGCC)');
        tDisp = strrep(tDisp, 'Coal PC', 'Coal (PC)');
        labelsB{i} = sprintf('%s  %s', tDisp, pDisp);
        barCols(i, :) = polColorMap(pTxt);
    end
    labelsB{nBars} = 'Remaining 4 IGCC pairs';
    barCols(nBars, :) = colGray;

    hb = barh(ax2, 1:nBars, shares, 0.64, 'FaceColor', 'flat', 'EdgeColor', 'none');
    hb.CData = barCols;
    set(ax2, 'YDir', 'reverse', 'YTick', 1:nBars, 'YTickLabel', labelsB, ...
        'TickLabelInterpreter', 'tex', 'FontSize', 9.6, 'Box', 'off', 'TickDir', 'out');

    for i = 1:nBars
        text(ax2, shares(i) + 0.50, i, sprintf('%.1f%% ($%.2fB/yr)', shares(i), dmgsB(i)), ...
            'VerticalAlignment', 'middle', 'HorizontalAlignment', 'left', ...
            'FontSize', 9.2, 'FontWeight', 'bold', 'Color', colDark);
    end

    xlim(ax2, [0, 46.0]);
    ylim(ax2, [0.3, nBars + 0.7]);
    xlabel(ax2, 'Share of Total Uncertainty, I_{p,t} (%)', 'FontSize', 11.2, 'FontWeight', 'bold');
    title(ax2, 'B. Full Post-CMP-400 Uncertainty Share', 'FontSize', 12.2, 'FontWeight', 'bold', 'Color', colDark);
    grid(ax2, 'on'); ax2.GridAlpha = 0.18; ax2.YGrid = 'off';

    % inset donut
    nh3Tot = sum(Tf.importance_share_pct(Tf.pollutant == "NH3"));
    noxTot = sum(Tf.importance_share_pct(Tf.pollutant == "NOx"));
    pmTot  = sum(Tf.importance_share_pct(Tf.pollutant == "PM2.5"));
    so2Tot = sum(Tf.importance_share_pct(Tf.pollutant == "SO2"));
    totB   = sum(Tf.delta_dmg_B);

    ax2Pos = ax2.Position;
    axDonut = axes(fig, 'Position', [ax2Pos(1) + ax2Pos(3)*0.40, ax2Pos(2) + ax2Pos(4)*0.03, ...
                                     ax2Pos(3)*0.60, ax2Pos(4)*0.44]);
    hold(axDonut, 'on');
    axis(axDonut, 'equal');
    xlim(axDonut, [-1.95, 1.95]);
    ylim(axDonut, [-1.42, 1.66]);
    axis(axDonut, 'off');

    donutShares = [nh3Tot, noxTot, pmTot, so2Tot];
    donutCols   = [colCrimson; colBlue; colAmber; colTeal];
    rIn = 0.56; rOut = 1.00;
    theta0 = 90.0;

    for s = 1:4
        dTheta = 360.0 * (donutShares(s) / 100.0);
        theta1 = theta0 - dTheta;
        thArc = linspace(deg2rad(theta0), deg2rad(theta1), 80);
        xRing = [rOut * cos(thArc), fliplr(rIn * cos(thArc))];
        yRing = [rOut * sin(thArc), fliplr(rIn * sin(thArc))];
        patch(axDonut, xRing, yRing, donutCols(s, :), 'EdgeColor', 'w', 'LineWidth', 1.4);
        theta0 = theta1;
    end

    text(axDonut, 0, 0.10, sprintf('$%.2fB/yr', totB), ...
        'HorizontalAlignment', 'center', 'VerticalAlignment', 'middle', ...
        'FontSize', 8.4, 'FontWeight', 'bold', 'Color', colDark);
    text(axDonut, 0, -0.18, 'Total Spread', ...
        'HorizontalAlignment', 'center', 'VerticalAlignment', 'middle', ...
        'FontSize', 7.4, 'Color', [0.35 0.40 0.48]);

    text(axDonut, 1.12, -0.25, sprintf('NH_3\n%.1f%%', nh3Tot), ...
        'HorizontalAlignment', 'left', 'VerticalAlignment', 'middle', ...
        'FontSize', 9.2, 'FontWeight', 'bold', 'Color', colCrimson);
    text(axDonut, -1.12, -0.45, sprintf('NO_x\n%.1f%%', noxTot), ...
        'HorizontalAlignment', 'right', 'VerticalAlignment', 'middle', ...
        'FontSize', 9.2, 'FontWeight', 'bold', 'Color', colBlue);
    text(axDonut, -1.04, 0.72, sprintf('PM_{2.5}\n%.1f%%', pmTot), ...
        'HorizontalAlignment', 'right', 'VerticalAlignment', 'middle', ...
        'FontSize', 9.2, 'FontWeight', 'bold', 'Color', colAmber);

    so2MidRad = deg2rad(90.0 + 360.0 * (so2Tot / 200.0));
    plot(axDonut, [0.98*cos(so2MidRad), -0.18], [0.98*sin(so2MidRad), 1.18], ...
        '-', 'Color', colTeal, 'LineWidth', 0.9);
    text(axDonut, -0.22, 1.20, sprintf('SO_2: %.1f%%', so2Tot), ...
        'HorizontalAlignment', 'right', 'VerticalAlignment', 'middle', ...
        'FontSize', 9.0, 'FontWeight', 'bold', 'Color', colTeal);

    text(axDonut, 0, 1.50, 'Share by Pollutant', ...
        'HorizontalAlignment', 'center', 'VerticalAlignment', 'bottom', ...
        'FontSize', 10.0, 'FontWeight', 'bold', 'Color', colDark);

    % arrow in top-right corner (inches coords)
    drawnow;
    p1 = ax1.Position;
    uCorner = (log10(2500) - log10(xLims(1))) / (log10(xLims(2)) - log10(xLims(1)));
    vCorner = (log10(240)  - log10(yLims(1))) / (log10(yLims(2)) - log10(yLims(1)));
    insetIn = 0.045;
    cx = (p1(1) + p1(3)*uCorner) * W_in - insetIn;
    cy = (p1(2) + p1(4)*vCorner) * H_in - insetIn;
    hLeg = 0.17;
    hw   = 0.042;
    sLen = 0.12;
    s2   = sqrt(2);
    mx   = -hLeg / 2;  my = -hLeg / 2;
    ux   = -1 / s2;    uy = -1 / s2;
    nx   = -1 / s2;    ny =  1 / s2;
    vx = cx + [0, -hLeg, mx + hw*nx, mx + hw*nx + sLen*ux, mx - hw*nx + sLen*ux, mx - hw*nx, 0];
    vy = cy + [0,     0, my + hw*ny, my + hw*ny + sLen*uy, my - hw*ny + sLen*uy, my - hw*ny, -hLeg];
    arrCol = [0.35 0.40 0.48];
    axOv = axes(fig, 'Position', [0 0 1 1], 'Units', 'normalized', 'Visible', 'off', ...
        'XLim', [0 W_in], 'YLim', [0 H_in], 'HitTest', 'off');
    patch(axOv, vx, vy, arrCol, 'EdgeColor', 'none');
    text(axOv, cx - hLeg - 0.06, cy + 0.01, 'Higher \DeltaD', ...
        'FontSize', 9.2, 'FontWeight', 'bold', 'Color', arrCol, ...
        'HorizontalAlignment', 'right', 'VerticalAlignment', 'top', ...
        'BackgroundColor', [1 1 1 0.88], 'Margin', 1);

    exportgraphics(fig, outPng, 'Resolution', 300);
    close(fig);
    fprintf('Saved %s\n', outPng);
end
