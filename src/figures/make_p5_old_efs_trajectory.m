function make_p5_old_efs_trajectory()
% MAKE_P5_OLD_EFS_TRAJECTORY Figure P5: National damage and CO2 trajectories.
%   Plots total old-EF damages for Reference, NZ, and NZ-LowCCS across the
%   48 contiguous states, alongside CO2 emissions over the same period.
%   Saves a 300 DPI PNG and its underlying trajectory CSVs.

    repoDir = fileparts(fileparts(fileparts(mfilename('fullpath'))));
    dataDir = fullfile(repoDir, 'data', 'gcam_outputs');
    numDir = fullfile(repoDir, 'results', 'tables');
    outDir = fullfile(repoDir, 'results', 'figures');
    if ~exist(numDir, 'dir'), mkdir(numDir); end
    if ~exist(outDir, 'dir'), mkdir(outDir); end

    years = [2021, 2025, 2030, 2035, 2040, 2045, 2050];
    scenarioNames = {'Reference', 'NZ', 'NZLowCCS'};
    excludedStates = ["AK", "HI", "PR", "DC", "USA", ""];
    damages = zeros(numel(scenarioNames), numel(years));

    for si = 1:numel(scenarioNames)
        inputCsv = fullfile(dataDir, ...
            sprintf('aggregated_damages_by_state_and_tech_%s_low_gas_stack.csv', scenarioNames{si}));
        T = readtable(inputCsv, 'TextType', 'string', 'VariableNamingRule', 'preserve');
        state = strtrim(T.('State'));
        T = T(~ismember(state, excludedStates), :);

        for yi = 1:numel(years)
            col = sprintf('Total Damages (%d) (old EFs) ($2011)', years(yi));
            damages(si, yi) = sum(T.(col), 'omitnan') / 1e9;
        end
    end

    co2Table = readtable( ...
        fullfile(dataDir, 'P5_co2_emissions_trajectory_2021_2050.csv'), ...
        'VariableNamingRule', 'preserve');
    if ~isequal(co2Table.Year(:)', years)
        error('P5:InvalidCO2Years', ...
            'CO2 emissions data must contain the P5 trajectory years in order.');
    end
    co2Emissions = [
        co2Table.Reference'
        co2Table.NZ'
        co2Table.NZLowCCS'
    ];

    trajectory = table(years(:), damages(1, :)', damages(2, :)', damages(3, :)', ...
        'VariableNames', {'Year', 'Reference', 'NZ', 'NZLowCCS'});
    writetable(trajectory, fullfile(numDir, 'P5_old_efs_trajectory_2021_2050.csv'));

    outPng = fullfile(outDir, 'P5_old_efs_trajectory_core.png');
    fig = figure('Visible', 'off', 'Color', 'w', 'Position', [50 50 1320 560]);
    try
        theme(fig, 'light');
    catch ME
        warning('P5:LightThemeUnavailable', ...
            'Could not apply the light figure theme; using explicit light axes styling. %s', ...
            ME.message);
    end
    set(fig, 'DefaultAxesFontName', 'Helvetica', 'DefaultTextFontName', 'Helvetica', ...
        'DefaultTextInterpreter', 'none', ...
        'DefaultAxesTickLabelInterpreter', 'none');

    colReference = [100, 116, 139] / 255;
    colNz = [220, 38, 38] / 255;
    colLowCcs = [13, 148, 136] / 255;
    colDark = [31, 41, 55] / 255;

    ax1 = axes(fig, 'Position', [0.08, 0.16, 0.39, 0.65]);
    ax1.Color = 'w';
    ax1.XColor = colDark;
    ax1.YColor = colDark;
    hold(ax1, 'on');
    plot(ax1, years, damages(1, :), '-o', ...
        'Color', colReference, 'LineWidth', 1.8, 'MarkerSize', 5, ...
        'MarkerFaceColor', 'w', 'MarkerEdgeColor', colReference);
    plot(ax1, years, damages(2, :), '-o', ...
        'Color', colNz, 'LineWidth', 1.8, 'MarkerSize', 5, ...
        'MarkerFaceColor', colNz, 'MarkerEdgeColor', colNz);
    plot(ax1, years, damages(3, :), '-o', ...
        'Color', colLowCcs, 'LineWidth', 1.8, 'MarkerSize', 5, ...
        'MarkerFaceColor', 'w', 'MarkerEdgeColor', colLowCcs);
    set(ax1, 'XTick', years, 'FontSize', 8.5, 'Box', 'off', 'TickDir', 'out');
    xlim(ax1, [2021, 2065]);
    ylim(ax1, [0, 20]);
    yticks(ax1, 0:5:20);
    xlabel(ax1, 'Year', 'FontSize', 10, 'FontWeight', 'normal');
    ylabel(ax1, sprintf('National Annual Health Damages\n(2011 US$ Billion / yr)'), ...
        'FontSize', 9.5, 'FontWeight', 'normal');
    panelTitleA = title(ax1, 'A. National Damage Trajectories', ...
        'FontSize', 11, 'FontWeight', 'normal', 'Color', colDark);
    panelTitleA.Units = 'normalized';
    panelTitleA.Position = [0.5, 1.08, 0];
    grid(ax1, 'on');
    ax1.GridColor = [0.55, 0.58, 0.64];
    ax1.GridAlpha = 0.18;
    ax1.XGrid = 'off';

    lineColors = {colReference, colNz, colLowCcs};
    scenarioNames = {'Reference', 'NZ', 'NZ-LowCCS'};
    for i = 1:3
        text(ax1, 2050.8, damages(i, end), ...
            sprintf('%s\n$%.2fB/yr', scenarioNames{i}, damages(i, end)), ...
            'HorizontalAlignment', 'left', 'VerticalAlignment', 'middle', ...
            'FontSize', 8, 'FontWeight', 'normal', 'Color', lineColors{i});
    end

    ax2 = axes(fig, 'Position', [0.56, 0.16, 0.39, 0.65]);
    ax2.Color = 'w';
    ax2.XColor = colDark;
    ax2.YColor = colDark;
    hold(ax2, 'on');
    plot(ax2, years, co2Emissions(1, :), '-o', ...
        'Color', colReference, 'LineWidth', 1.6, 'MarkerSize', 4.5, ...
        'MarkerFaceColor', 'w', 'MarkerEdgeColor', colReference);
    plot(ax2, years, co2Emissions(2, :), '-o', ...
        'Color', colNz, 'LineWidth', 1.6, 'MarkerSize', 4.5, ...
        'MarkerFaceColor', colNz, 'MarkerEdgeColor', colNz);
    plot(ax2, years, co2Emissions(3, :), '-o', ...
        'Color', colLowCcs, 'LineWidth', 1.6, 'MarkerSize', 4.5, ...
        'MarkerFaceColor', 'w', 'MarkerEdgeColor', colLowCcs);
    set(ax2, 'XTick', years, 'FontSize', 8.5, 'Box', 'off', 'TickDir', 'out');
    xlim(ax2, [2021, 2065]);
    maxCO2 = max(co2Emissions, [], 'all');
    minCO2 = min(co2Emissions, [], 'all');
    yPadding = 0.08 * (maxCO2 - minCO2);
    ylim(ax2, [min(0, minCO2) - yPadding, maxCO2 + yPadding]);
    xlabel(ax2, 'Year', 'FontSize', 10, 'FontWeight', 'normal');
    ylabel(ax2, sprintf('Net Annual CO2 Emissions\n(MtCO2 / yr)'), ...
        'FontSize', 9.5, 'FontWeight', 'normal');
    panelTitleB = title(ax2, 'B. Net National CO2 Emissions', ...
        'FontSize', 11, 'FontWeight', 'normal', 'Color', colDark);
    panelTitleB.Units = 'normalized';
    panelTitleB.Position = [0.5, 1.08, 0];
    grid(ax2, 'on');
    ax2.GridColor = [0.55, 0.58, 0.64];
    ax2.GridAlpha = 0.18;
    ax2.XGrid = 'off';

    co2LabelOffsets = [0, 0.035, -0.035] * maxCO2;
    for i = 1:3
        text(ax2, 2050.8, co2Emissions(i, end) + co2LabelOffsets(i), ...
            sprintf('%s\n%.0f MtCO2/yr', scenarioNames{i}, co2Emissions(i, end)), ...
            'HorizontalAlignment', 'left', 'VerticalAlignment', 'middle', ...
            'FontSize', 8, 'FontWeight', 'normal', ...
            'Color', lineColors{i});
    end

    sgtitle(fig, 'National Damages and CO2 Emissions', ...
        'FontSize', 12.5, 'FontWeight', 'bold', 'Color', colDark);

    scale_figure_fonts(fig);
    textObjects = findall(fig, 'Type', 'text');
    set(textObjects, 'FontName', 'Helvetica', 'Interpreter', 'none');
    axesObjects = findall(fig, 'Type', 'axes');
    set(axesObjects, 'FontName', 'Helvetica', 'TickLabelInterpreter', 'none');
    exportgraphics(fig, outPng, 'Resolution', 300);
    close(fig);
    fprintf('Saved %s\n', outPng);
    fprintf('Saved %s\n', fullfile(numDir, 'P5_old_efs_trajectory_2021_2050.csv'));
    fprintf('Using %s\n', fullfile(dataDir, 'P5_co2_emissions_trajectory_2021_2050.csv'));
end
