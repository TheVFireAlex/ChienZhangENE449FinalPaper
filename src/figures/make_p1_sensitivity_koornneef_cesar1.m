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
    kHighBio0 = getVal("koornneef_high_bio0", "total_damages_B");
    kHighBio  = getVal("koornneef_high_bio", "total_damages_B");

    kLowAll4  = getVal("koornneef_low_all4_bio0", "total_damages_B");
    mMed0     = getVal("mcneil_med_bio0", "total_damages_B");
    mMedB     = getVal("mcneil_med_bio", "total_damages_B");
    kHighAll4 = getVal("koornneef_high_all4_bio", "total_damages_B");

    fig = figure('Visible', 'off', 'Color', 'w', 'Units', 'inches', 'Position', [0.5 0.5 10.6 5.0]);
    try, theme(fig, 'light'); catch, end
    set(fig, 'DefaultAxesFontName', 'Helvetica', 'DefaultTextFontName', 'Helvetica');

    colGray    = [100, 116, 139] / 255;
    colTeal    = [ 13, 148, 136] / 255;
    colBlue    = [ 37,  99, 235] / 255;
    colAmber   = [217, 119,   6] / 255;
    colCrimson = [220,  38,  38] / 255;
    colDark    = [ 31,  41,  55] / 255;
    colScenario = [120, 113, 108] / 255;
    colBioShade = [0.91, 0.88, 0.82];

    % Panel A
    ax1 = axes(fig, 'Position', [0.062, 0.175, 0.395, 0.735]);
    hold(ax1, 'on');

    cats = {'NZ Legacy', 'NZ Lit. Low', 'NZ Updated', ...
            'NZ Lit. High', 'NZ CMP-400', 'NZ + CESAR1'};
    x = (1:numel(cats)) - 0.25;

    lowBioAdd  = 0;
    highBioAdd = kHighBio - kHighBio0;
    barWidth = 0.60;
    baseVals = [nzOld, kLowAll4, mMed0, kHighAll4 - highBioAdd, ...
                nzCmp, cesMean0];
    bioAdd   = [0, lowBioAdd, mMedB - mMed0, highBioAdd, ...
                0, cesMeanB - cesMean0];

    b1 = bar(ax1, x, baseVals, barWidth, 'FaceColor', 'flat', 'EdgeColor', 'none');
    b1.CData = repmat(colScenario, numel(cats), 1);

    for i = 2:6
        if bioAdd(i) > 0.001
            rectangle(ax1, 'Position', [x(i)-barWidth/2, baseVals(i), barWidth, bioAdd(i)], ...
                'FaceColor', colBioShade, 'EdgeColor', colScenario, 'LineWidth', 1.2);
        end
    end

    labelX = x(end) + 0.55;
    lineEndX = labelX - 0.12;
    plot(ax1, [x(1)-0.55, lineEndX], [referenceTotal, referenceTotal], ...
        '--', 'Color', colDark, 'LineWidth', 1.5);
    plot(ax1, [x(1)-0.55, lineEndX], [nzlowccsCmp, nzlowccsCmp], ...
        '--', 'Color', colGray, 'LineWidth', 1.5);
    text(ax1, labelX, referenceTotal + 0.12, sprintf('Reference\n$%.2fB/yr', referenceTotal), ...
        'HorizontalAlignment', 'left', 'VerticalAlignment', 'bottom', ...
        'FontSize', 9.5, 'FontWeight', 'bold', 'Color', colDark, ...
        'BackgroundColor', [1 1 1 0.88], 'Margin', 1.5);
    text(ax1, labelX, nzlowccsCmp + 0.12, sprintf('NZ-LowCCS\n$%.2fB/yr', nzlowccsCmp), ...
        'HorizontalAlignment', 'left', 'VerticalAlignment', 'bottom', ...
        'FontSize', 9.0, 'FontWeight', 'bold', 'Color', colGray, ...
        'BackgroundColor', [1 1 1 0.88], 'Margin', 1.5);

    totVals = baseVals + bioAdd;
    for i = 1:numel(x)
        text(ax1, x(i), totVals(i) + 0.40, sprintf('$%.2fB', totVals(i)), ...
            'HorizontalAlignment', 'center', 'VerticalAlignment', 'bottom', 'FontSize', 9.5, 'FontWeight', 'bold', 'Color', colDark);
    end

    hOther = patch(ax1, NaN, NaN, colScenario, 'EdgeColor', 'none');
    hBioPx = patch(ax1, NaN, NaN, colBioShade, 'EdgeColor', colScenario, 'LineWidth', 1.2);
    legend(ax1, [hBioPx, hOther], ...
        {'Biomass NH_3', 'Other damages'}, ...
        'Location', 'northeast', 'Box', 'off', 'FontSize', 8.8);

    set(ax1, 'XTick', x, 'XTickLabel', cats, 'TickLabelInterpreter', 'tex', 'FontSize', 9.2, 'Box', 'off', 'TickDir', 'out');
    xtickangle(ax1, 30);
    ylim(ax1, [0, 25.0]);
    xlim(ax1, [0.1, 8.0]);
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

    topN = 10;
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
    labelsB{nBars} = 'Remaining 6 pairs';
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
    title(ax2, 'B. Uncertainty Share', 'FontSize', 12.0, 'FontWeight', 'bold', 'Color', colDark);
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
