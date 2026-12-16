function make_p6_damage_comparison()
% MAKE_P6_DAMAGE_COMPARISON Figure P6: CMP-400 and Updated damages.
%   Panel A: 2021-2050 Reference, NZ, and NZLowCCS damage trajectories with
%            Updated (McNeil median amine NH3) and NZ/NZLowCCS CMP-400 comparisons.
%   Panel B: 2050 pollutant damage bridge from NZ / Legacy to NZ / Updated.
%   Saves a 300 DPI PNG and the trajectory and waterfall source tables.

    repoDir = fileparts(fileparts(fileparts(mfilename('fullpath'))));
    dataDir = fullfile(repoDir, 'data', 'gcam_outputs');
    figureDataDir = fullfile(dataDir, 'figure_data');
    numDir = fullfile(repoDir, 'results', 'tables');
    outDir = fullfile(repoDir, 'results', 'figures');
    if ~exist(numDir, 'dir'), mkdir(numDir); end
    if ~exist(outDir, 'dir'), mkdir(outDir); end

    years = [2021, 2025, 2030, 2035, 2040, 2045, 2050];
    excludedStates = ["AK", "HI", "PR", "DC", "USA", ""];
    scenarioFiles = {'Reference', 'NZ', 'NZLowCCS'};
    medianTotals = zeros(3, numel(years));
    figureData = cell(1, numel(scenarioFiles));
    for si = 1:numel(scenarioFiles)
        figureData{si} = readtable( ...
            fullfile(figureDataDir, ...
            sprintf('state_tech_damages_%s_low_gas_stack.csv', scenarioFiles{si})), ...
            'TextType', 'string', 'VariableNamingRule', 'preserve');
        state = strtrim(figureData{si}.('State'));
        figureData{si} = figureData{si}(~ismember(state, excludedStates), :);

        for yi = 1:numel(years)
            col = sprintf('Total Damages (%d) (new EFs + amine_med with_bio) ($2011)', years(yi));
            medianTotals(si, yi) = sum(figureData{si}.(col), 'omitnan') / 1e9;
        end
    end
    nzFigureData = figureData{2};

    cmpScenarios = {'NZ', 'NZLowCCS'};
    cmpTotals = zeros(numel(cmpScenarios), numel(years));
    for si = 1:numel(cmpScenarios)
        cmpTable = readtable( ...
            fullfile(dataDir, ...
            sprintf('aggregated_damages_by_state_and_tech_%s_low_gas_stack.csv', ...
            cmpScenarios{si})), ...
            'TextType', 'string', 'VariableNamingRule', 'preserve');
        state = strtrim(cmpTable.('State'));
        cmpTable = cmpTable(~ismember(state, excludedStates), :);
        for yi = 1:numel(years)
            cmpCol = sprintf('Total Damages (%d) (new EFs) ($2011)', years(yi));
            cmpTotals(si, yi) = sum(cmpTable.(cmpCol), 'omitnan') / 1e9;
        end
    end
    nzCmpTotal = cmpTotals(1, :);
    nzlowccsCmpTotal = cmpTotals(2, :);
    nzMedianTotal = medianTotals(2, :);

    trajectory = table(years(:), medianTotals(1, :)', medianTotals(2, :)', ...
        medianTotals(3, :)', nzCmpTotal(:), nzlowccsCmpTotal(:), ...
        'VariableNames', {'Year', 'Reference_Median', 'NZ_Median', ...
        'NZLowCCS_Median', 'NZ_CMP', 'NZLowCCS_CMP'});
    writetable(trajectory, fullfile(numDir, 'P6_damage_trajectories_2021_2050.csv'));

    pollutants = {'SO2', 'NOx', 'PM2.5', 'NH3'};
    pollutantDeltas = zeros(1, numel(pollutants));
    for pi = 1:numel(pollutants)
        pollutant = pollutants{pi};
        oldCol = sprintf('%s Damages (2050) (old EFs) ($2011)', pollutant);
        if strcmp(pollutant, 'NH3')
            mcneilCol = 'NH3 Damages (2050) (amine_med) ($2011)';
        else
            mcneilCol = sprintf('%s Damages (2050) (new EFs) ($2011)', pollutant);
        end
        oldDamage = sum(nzFigureData.(oldCol), 'omitnan');
        mcneilDamage = sum(nzFigureData.(mcneilCol), 'omitnan');
        pollutantDeltas(pi) = (mcneilDamage - oldDamage) / 1e9;
    end

    startTotal = sum(nzFigureData.('Total Damages (2050) (old EFs) ($2011)'), 'omitnan') / 1e9;
    endTotal = nzMedianTotal(end);
    if abs(sum(pollutantDeltas) - (endTotal - startTotal)) > 1e-6
        error('Pollutant deltas do not reconcile to the NZ / Legacy and NZ / Updated totals.');
    end

    cumulative = startTotal;
    bridgeValues = zeros(numel(pollutants) + 2, 3);
    bridgeLabels = [{'NZ / Legacy'}, pollutants, {'NZ / Updated'}]';
    bridgeValues(1, :) = [NaN, cumulative, cumulative];
    for pi = 1:numel(pollutants)
        cumulative = cumulative + pollutantDeltas(pi);
        bridgeValues(pi + 1, :) = [pollutantDeltas(pi), cumulative, cumulative];
    end
    bridgeValues(end, :) = [NaN, endTotal, endTotal];
    waterfall = table(bridgeLabels, bridgeValues(:, 1), bridgeValues(:, 2), ...
        'VariableNames', {'Component', 'Step_Change_B', 'Cumulative_Total_B'});
    writetable(waterfall, fullfile(numDir, 'P6_2050_pollutant_waterfall.csv'));

    outPng = fullfile(outDir, 'P6_damage_comparison_core.png');
    fig = figure('Visible', 'off', 'Color', 'w', 'Position', [50 50 1320 560]);
    try
        theme(fig, 'light');
    catch ME
        warning('P6:LightThemeUnavailable', ...
            'Could not apply the light figure theme; using explicit light axes styling. %s', ...
            ME.message);
    end
    set(fig, 'DefaultAxesFontName', 'Helvetica', 'DefaultTextFontName', 'Helvetica');

    colReference = [100, 116, 139] / 255;
    colCrimson = [220, 38, 38] / 255;
    colTeal = [13, 148, 136] / 255;
    colNox = [37, 99, 235] / 255;
    colAmber = [217, 119, 6] / 255;
    colDark = [31, 41, 55] / 255;

    % Panel A: median trajectories and NZ/NZLowCCS CMP-400 comparisons
    ax1 = axes(fig, 'Position', [0.08, 0.16, 0.39, 0.65]);
    ax1.Color = 'w';
    ax1.XColor = colDark;
    ax1.YColor = colDark;
    hold(ax1, 'on');
    hReferenceMedian = plot(ax1, years, medianTotals(1, :), '-o', 'Color', colReference, ...
        'LineWidth', 1.6, 'MarkerSize', 4.5, 'MarkerFaceColor', 'w', ...
        'MarkerEdgeColor', colReference);
    hLowCcsMedian = plot(ax1, years, medianTotals(3, :), '-o', 'Color', colTeal, ...
        'LineWidth', 1.6, 'MarkerSize', 4.5, 'MarkerFaceColor', 'w', ...
        'MarkerEdgeColor', colTeal);
    hNzMedian = plot(ax1, years, medianTotals(2, :), '-o', 'Color', colCrimson, ...
        'LineWidth', 1.7, 'MarkerSize', 4.5, 'MarkerFaceColor', colCrimson, ...
        'MarkerEdgeColor', colCrimson);
    hNzCmp = plot(ax1, years, nzCmpTotal, ':', 'Color', colCrimson, ...
        'LineWidth', 1.6);
    hLowCcsCmp = plot(ax1, years, nzlowccsCmpTotal, ':', 'Color', colTeal, ...
        'LineWidth', 1.6);
    set(ax1, 'XTick', years, 'FontSize', 10.0, 'Box', 'off', 'TickDir', 'out');
    xlim(ax1, [2021, 2067]);
    ylim(ax1, [0, 20]);
    yticks(ax1, 0:5:20);
    xlabel(ax1, 'Year', 'FontSize', 11.0, 'FontWeight', 'normal');
    ylabel(ax1, sprintf('National Annual Health Damages\n(2011 US$ Billion / yr)'), ...
        'FontSize', 11.0, 'FontWeight', 'normal');
    panelTitleA = title(ax1, 'A. National Damage Trajectories', ...
        'FontSize', 12.0, 'FontWeight', 'bold', 'Color', colDark);
    panelTitleA.Units = 'normalized';
    panelTitleA.Position = [0.5, 1.08, 0];
    grid(ax1, 'on');
    ax1.GridColor = [0.55, 0.58, 0.64];
    ax1.GridAlpha = 0.18;
    ax1.XGrid = 'off';

    legend(ax1, ...
        [hReferenceMedian, hNzMedian, hNzCmp, hLowCcsMedian, hLowCcsCmp], ...
        {'Reference / Updated', 'NZ / Updated', 'NZ / CMP-400', ...
        'NZ-LowCCS / Updated', 'NZ-LowCCS / CMP-400'}, ...
        'Location', 'northeast', 'Box', 'off', 'FontSize', 9.0);

    labelX = 2050.8;
    if round(medianTotals(3, end), 2) == round(nzlowccsCmpTotal(end), 2)
        sharedLowCcsValue = mean([medianTotals(3, end), nzlowccsCmpTotal(end)]);
        endLabels = [
            medianTotals(1, end), medianTotals(1, end)
            medianTotals(2, end), medianTotals(2, end)
            nzCmpTotal(end), nzCmpTotal(end) + 0.55
            sharedLowCcsValue, sharedLowCcsValue - 0.55
        ];
    else
        endLabels = [
            medianTotals(1, end), medianTotals(1, end)
            medianTotals(2, end), medianTotals(2, end)
            nzCmpTotal(end), nzCmpTotal(end) + 0.55
            medianTotals(3, end), medianTotals(3, end) - 0.3
            nzlowccsCmpTotal(end), nzlowccsCmpTotal(end) + 0.3
        ];
    end
    for i = 1:size(endLabels, 1)
        text(ax1, labelX, endLabels(i, 2), ...
            sprintf('$%.2fB/yr', endLabels(i, 1)), ...
            'HorizontalAlignment', 'left', 'VerticalAlignment', 'middle', ...
            'FontSize', 9.5, 'FontWeight', 'normal', 'Color', colDark);
    end

    % Panel B: 2050 pollutant-by-pollutant bridge from NZ / Legacy to NZ / Updated
    ax2 = axes(fig, 'Position', [0.56, 0.16, 0.39, 0.65]);
    ax2.Color = 'w';
    ax2.XColor = colDark;
    ax2.YColor = colDark;
    hold(ax2, 'on');
    bridgeColors = [colTeal; colNox; colAmber; colCrimson];
    x = 1:6;
    barWidth = 0.58;

    patch(ax2, [x(1)-barWidth/2, x(1)+barWidth/2, x(1)+barWidth/2, x(1)-barWidth/2], ...
        [0, 0, startTotal, startTotal], colReference, 'EdgeColor', 'w', 'LineWidth', 0.7);
    text(ax2, x(1), startTotal + 0.65, sprintf('$%.2fB', startTotal), ...
        'HorizontalAlignment', 'center', 'FontSize', 9.8, ...
        'FontWeight', 'normal', 'Color', colDark);

    cumulative = startTotal;
    for pi = 1:numel(pollutants)
        left = x(pi) + barWidth/2;
        right = x(pi+1) - barWidth/2;
        plot(ax2, [left, right], [cumulative, cumulative], ...
            '-', 'Color', [0.55, 0.58, 0.64], 'LineWidth', 0.8);

        nextCumulative = cumulative + pollutantDeltas(pi);
        lower = min(cumulative, nextCumulative);
        upper = max(cumulative, nextCumulative);
        patch(ax2, [x(pi+1)-barWidth/2, x(pi+1)+barWidth/2, ...
            x(pi+1)+barWidth/2, x(pi+1)-barWidth/2], ...
            [lower, lower, upper, upper], bridgeColors(pi, :), ...
            'EdgeColor', 'w', 'LineWidth', 0.7);
        textY = upper + 0.65;
        text(ax2, x(pi+1), textY, sprintf('%+.2f', pollutantDeltas(pi)), ...
            'HorizontalAlignment', 'center', 'FontSize', 9.8, ...
            'FontWeight', 'normal', 'Color', colDark);
        cumulative = nextCumulative;
    end

    plot(ax2, [x(5)+barWidth/2, x(6)-barWidth/2], [cumulative, cumulative], ...
        '-', 'Color', [0.55, 0.58, 0.64], 'LineWidth', 0.8);
    patch(ax2, [x(6)-barWidth/2, x(6)+barWidth/2, x(6)+barWidth/2, x(6)-barWidth/2], ...
        [0, 0, endTotal, endTotal], colDark, 'EdgeColor', 'w', 'LineWidth', 0.7);
    text(ax2, x(6), endTotal + 0.65, sprintf('$%.2fB', endTotal), ...
        'HorizontalAlignment', 'center', 'FontSize', 9.8, ...
        'FontWeight', 'normal', 'Color', colDark);

    set(ax2, 'XTick', x, ...
        'XTickLabel', {'NZ / Legacy', 'SO_2', 'NO_x', 'PM_{2.5}', 'NH_3', 'NZ / Updated'}, ...
        'TickLabelInterpreter', 'tex', 'FontSize', 10.0, 'Box', 'off', 'TickDir', 'out');
    xlim(ax2, [0.45, 6.55]);
    ylim(ax2, [0, 20]);
    yticks(ax2, 0:5:20);
    ylabel(ax2, sprintf('2050 National Annual Damages\n(2011 US$ Billion / yr)'), ...
        'FontSize', 11.0, 'FontWeight', 'normal');
    panelTitleB = title(ax2, 'B. 2050 Change by Pollutant: NZ / Legacy to NZ / Updated', ...
        'FontSize', 12.0, 'FontWeight', 'bold', 'Color', colDark);
    panelTitleB.Units = 'normalized';
    panelTitleB.Position = [0.5, 1.08, 0];
    grid(ax2, 'on');
    ax2.GridColor = [0.55, 0.58, 0.64];
    ax2.GridAlpha = 0.18;
    ax2.XGrid = 'off';

    sgtitle(fig, 'National Health Damages Across Scenarios', ...
        'FontSize', 13.5, 'FontWeight', 'bold', 'Color', colDark);

    scale_figure_fonts(fig);
    exportgraphics(fig, outPng, 'Resolution', 300);
    close(fig);
    fprintf('Saved %s\n', outPng);
    fprintf('Saved %s\n', fullfile(numDir, 'P6_damage_trajectories_2021_2050.csv'));
    fprintf('Saved %s\n', fullfile(numDir, 'P6_2050_pollutant_waterfall.csv'));
end
