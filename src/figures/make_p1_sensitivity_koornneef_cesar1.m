function make_p1_sensitivity_koornneef_cesar1()
% Figure P1: 2050 NZ sensitivity & uncertainty share

    repoDir  = fileparts(fileparts(fileparts(mfilename('fullpath'))));
    numDir   = fullfile(repoDir, 'results', 'tables');
    outDir   = fullfile(repoDir, 'results', 'figures');
    if ~exist(outDir, 'dir'), mkdir(outDir); end
    outPng   = fullfile(outDir, 'P1_sensitivity_koornneef_cesar1_core.png');

    Tnat = readtable(fullfile(numDir, 'national_sensitivity_2050.csv'), 'TextType', 'string');
    Trw  = readtable(fullfile(numDir, 'range_weighted_sensitivity_national_2050.csv'), 'TextType', 'string');

    getVal = @(cid, col) Tnat.(col)(Tnat.case_id == cid);

    referenceTotal = getVal("reference", "total_damages_B");
    nzOld          = getVal("nz_old_efs", "total_damages_B");
    nzlowccsCmp    = getVal("nzlowccs_cmp400", "total_damages_B");
    nzCmp          = getVal("cmp400_nh3_zero", "total_damages_B");

    cesMean0  = getVal("cesar1_mean_bio0", "total_damages_B");
    cesMeanB  = getVal("cesar1_mean_bio", "total_damages_B");
    cesHighB  = getVal("cesar1_high_bio", "total_damages_B");

    kLowAll4  = getVal("koornneef_low_all4_bio0", "total_damages_B");
    mMed0     = getVal("mcneil_med_bio0", "total_damages_B");
    mMedB     = getVal("mcneil_med_bio", "total_damages_B");
    kHighAll4 = getVal("koornneef_high_all4_bio", "total_damages_B");

    fig = figure('Visible', 'off', 'Color', 'w', 'Units', 'inches', 'Position', [0.5 0.5 10.6 5.2]);
    try, theme(fig, 'light'); catch, end
    set(fig, 'DefaultAxesFontName', 'Helvetica', 'DefaultTextFontName', 'Helvetica');

    colGray    = [100, 116, 139] / 255;
    colOld     = [148, 163, 184] / 255;
    colTeal    = [ 13, 148, 136] / 255;
    colBlue    = [ 37,  99, 235] / 255;
    colAmber   = [217, 119,   6] / 255;
    colCrimson = [220,  38,  38] / 255;
    colNavy    = [ 30,  58,  95] / 255;
    colDark    = [ 31,  41,  55] / 255;

    % Panel A
    ax1 = axes(fig, 'Position', [0.062, 0.175, 0.395, 0.735]);
    hold(ax1, 'on');

    cats = {'NZ Legacy', 'NZ CMP-400', 'NZ + CESAR1', ...
            'NZ Lit. Low', 'NZ Updated', ...
            'NZ Lit. High', 'NZ-LowCCS'};
    x = 1:numel(cats);

    baseVals = [nzOld, nzCmp, cesMean0, kLowAll4, mMed0, kHighAll4, nzlowccsCmp];
    bioAdd   = [0, 0, cesMeanB - cesMean0, 0, mMedB - mMed0, 0, 0];

    b1 = bar(ax1, x, baseVals, 0.60, 'FaceColor', 'flat', 'EdgeColor', 'none');
    b1.CData = [colOld; colTeal; colBlue; colAmber; colAmber; colCrimson; colGray];

    % bio proxy wedge on top of Bio=0
    for i = [3, 5]
        if bioAdd(i) > 0.001
            rectangle(ax1, 'Position', [x(i)-0.30, baseVals(i), 0.60, bioAdd(i)], ...
                'FaceColor', [1, 0.88, 0.78], 'EdgeColor', colCrimson, 'LineWidth', 1.2);
        end
    end

    % CESAR1 upper whisker (0.10 to 3.27 mg/kWh)
    plot(ax1, [3, 3], [cesMeanB, cesHighB], '-', 'Color', colNavy, 'LineWidth', 1.9);
    plot(ax1, [2.82, 3.18], [cesHighB, cesHighB], '-', 'Color', colNavy, 'LineWidth', 2.2);
    text(ax1, 3, cesHighB + 0.40, sprintf('Max:\n$%.2fB', cesHighB), ...
        'HorizontalAlignment', 'center', 'VerticalAlignment', 'bottom', 'FontSize', 9.0, 'Color', colNavy, 'FontWeight', 'bold');

    yline(ax1, referenceTotal, '--', 'Color', colDark, 'LineWidth', 1.5);
    text(ax1, 1.95, referenceTotal + 0.42, sprintf('Reference: $%.2fB/yr', referenceTotal), ...
        'HorizontalAlignment', 'center', 'VerticalAlignment', 'bottom', ...
        'FontSize', 9.5, 'FontWeight', 'bold', 'Color', colDark, ...
        'BackgroundColor', [1 1 1 0.88], 'Margin', 1.5);

    totVals = baseVals + bioAdd;
    for i = 1:numel(x)
        if i == 3
            text(ax1, x(i), baseVals(i)/2, sprintf('$%.2fB', totVals(i)), ...
                'HorizontalAlignment', 'center', 'VerticalAlignment', 'middle', 'FontSize', 8.0, 'FontWeight', 'bold', 'Color', 'w');
        elseif i == 4
            % Lit. Low sits right under ref line, nudge label above it
            text(ax1, x(i), max(totVals(i), referenceTotal) + 0.42, sprintf('$%.2fB', totVals(i)), ...
                'HorizontalAlignment', 'center', 'VerticalAlignment', 'bottom', 'FontSize', 9.5, 'FontWeight', 'bold', 'Color', colDark);
        elseif bioAdd(i) > 0.05
            text(ax1, x(i), totVals(i) + 0.40, sprintf('$%.2fB', totVals(i)), ...
                'HorizontalAlignment', 'center', 'VerticalAlignment', 'bottom', 'FontSize', 9.5, 'FontWeight', 'bold', 'Color', colDark);
            text(ax1, x(i), baseVals(i)/2, sprintf('Fossil:\n$%.2fB', baseVals(i)), ...
                'HorizontalAlignment', 'center', 'VerticalAlignment', 'middle', 'FontSize', 7.8, 'FontWeight', 'bold', 'Color', 'w');
        else
            text(ax1, x(i), totVals(i) + 0.40, sprintf('$%.2fB', totVals(i)), ...
                'HorizontalAlignment', 'center', 'VerticalAlignment', 'bottom', 'FontSize', 9.5, 'FontWeight', 'bold', 'Color', colDark);
        end
    end

    hBio0  = patch(ax1, NaN, NaN, colAmber, 'EdgeColor', 'none');
    hBioPx = patch(ax1, NaN, NaN, [1, 0.88, 0.78], 'EdgeColor', colCrimson, 'LineWidth', 1.2);
    hWhisk = plot(ax1, NaN, NaN, '-', 'Color', colNavy, 'LineWidth', 2.0);
    legend(ax1, [hBio0, hBioPx, hWhisk], ...
        {'Fossil-only NH_3 (biomass = 0)', '+ Biomass NH_3 (coal-PC proxy)', 'CESAR1 max (3.27 mg/kWh)'}, ...
        'Location', 'northwest', 'Box', 'off', 'FontSize', 8.8);

    set(ax1, 'XTick', x, 'XTickLabel', cats, 'TickLabelInterpreter', 'tex', 'FontSize', 9.2, 'Box', 'off', 'TickDir', 'out');
    xtickangle(ax1, 30);
    ylim(ax1, [0, 23.2]);
    xlim(ax1, [0.4, 7.6]);
    ylabel(ax1, '2050 Health Damages (2011 US$B/yr)', 'FontSize', 11.0, 'FontWeight', 'bold');
    title(ax1, 'A. 2050 Health Damages Across EF Sets', 'FontSize', 12.0, 'FontWeight', 'bold', 'Color', colDark);
    grid(ax1, 'on'); ax1.GridAlpha = 0.18; ax1.XGrid = 'off';

    % Panel B
    Tf = Trw(Trw.bracket_mode == "koornneef_bio0" & Trw.delta_dmg_M > 0, :);
    Tf = sortrows(Tf, 'delta_dmg_M', 'descend');

    polColorMap = containers.Map( ...
        {'NH3', 'NOx', 'PM2.5', 'SO2'}, ...
        {colCrimson, colBlue, colAmber, colTeal});

    ax2 = axes(fig, 'Position', [0.625, 0.145, 0.355, 0.765]);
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
        'TickLabelInterpreter', 'tex', 'FontSize', 9.2, 'Box', 'off', 'TickDir', 'out');

    for i = 1:nBars
        text(ax2, shares(i) + 0.55, i, sprintf('%.1f%% ($%.2fB/yr)', shares(i), dmgsB(i)), ...
            'VerticalAlignment', 'middle', 'HorizontalAlignment', 'left', ...
            'FontSize', 8.8, 'FontWeight', 'bold', 'Color', colDark);
    end

    xlim(ax2, [0, 49.0]);
    ylim(ax2, [0.3, nBars + 0.7]);
    xlabel(ax2, 'Share of Total Uncertainty, I_{p,t} (%)', 'FontSize', 11.0, 'FontWeight', 'bold');
    title(ax2, 'B. Literature Range Uncertainty Share', 'FontSize', 12.0, 'FontWeight', 'bold', 'Color', colDark);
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
        'FontSize', 8.2, 'FontWeight', 'bold', 'Color', colDark);
    text(axDonut, 0, -0.18, 'Total Spread', ...
        'HorizontalAlignment', 'center', 'VerticalAlignment', 'middle', ...
        'FontSize', 7.2, 'Color', [0.35 0.40 0.48]);

    text(axDonut, 1.12, -0.25, sprintf('NH_3\n%.1f%%', nh3Tot), ...
        'HorizontalAlignment', 'left', 'VerticalAlignment', 'middle', ...
        'FontSize', 8.8, 'FontWeight', 'bold', 'Color', colCrimson);
    text(axDonut, -1.12, -0.45, sprintf('NO_x\n%.1f%%', noxTot), ...
        'HorizontalAlignment', 'right', 'VerticalAlignment', 'middle', ...
        'FontSize', 8.8, 'FontWeight', 'bold', 'Color', colBlue);
    text(axDonut, -1.04, 0.72, sprintf('PM_{2.5}\n%.1f%%', pmTot), ...
        'HorizontalAlignment', 'right', 'VerticalAlignment', 'middle', ...
        'FontSize', 8.8, 'FontWeight', 'bold', 'Color', colAmber);

    so2MidRad = deg2rad(90.0 + 360.0 * (so2Tot / 200.0));
    plot(axDonut, [0.98*cos(so2MidRad), -0.18], [0.98*sin(so2MidRad), 1.18], ...
        '-', 'Color', colTeal, 'LineWidth', 0.9);
    text(axDonut, -0.22, 1.20, sprintf('SO_2: %.1f%%', so2Tot), ...
        'HorizontalAlignment', 'right', 'VerticalAlignment', 'middle', ...
        'FontSize', 8.6, 'FontWeight', 'bold', 'Color', colTeal);

    text(axDonut, 0, 1.50, 'Share by Pollutant', ...
        'HorizontalAlignment', 'center', 'VerticalAlignment', 'bottom', ...
        'FontSize', 9.6, 'FontWeight', 'bold', 'Color', colDark);

    exportgraphics(fig, outPng, 'Resolution', 300);
    close(fig);
    fprintf('Saved %s\n', outPng);
end
