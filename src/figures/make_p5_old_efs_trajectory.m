function make_p5_old_efs_trajectory()
% MAKE_P5_OLD_EFS_TRAJECTORY Figure P5: National 2021-2050 damage trajectories.
%   Plots total old-EF damages for Reference, NZ, and NZLowCCS across the
%   48 contiguous states. Saves a 300 DPI PNG and its underlying trajectory CSV.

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

    trajectory = table(years(:), damages(1, :)', damages(2, :)', damages(3, :)', ...
        'VariableNames', {'Year', 'Reference', 'NZ', 'NZLowCCS'});
    writetable(trajectory, fullfile(numDir, 'P5_old_efs_trajectory_2021_2050.csv'));

    outPng = fullfile(outDir, 'P5_old_efs_trajectory_core.png');
    fig = figure('Visible', 'off', 'Color', 'w', 'Position', [50 50 880 560]);
    try
        theme(fig, 'light');
    catch ME
        warning('P5:LightThemeUnavailable', ...
            'Could not apply the light figure theme; using explicit light axes styling. %s', ...
            ME.message);
    end
    set(fig, 'DefaultAxesFontName', 'Helvetica', 'DefaultTextFontName', 'Helvetica');

    colReference = [100, 116, 139] / 255;
    colNz = [220, 38, 38] / 255;
    colLowCcs = [13, 148, 136] / 255;
    colDark = [31, 41, 55] / 255;

    ax = axes(fig);
    ax.Position = [0.12, 0.15, 0.77, 0.74];
    ax.Color = 'w';
    ax.XColor = colDark;
    ax.YColor = colDark;
    hold(ax, 'on');
    plot(ax, years, damages(1, :), '-o', ...
        'Color', colReference, 'LineWidth', 2.0, 'MarkerSize', 5.5, ...
        'MarkerFaceColor', 'w', 'MarkerEdgeColor', colReference);
    plot(ax, years, damages(2, :), '-o', ...
        'Color', colNz, 'LineWidth', 2.0, 'MarkerSize', 5.5, ...
        'MarkerFaceColor', colNz, 'MarkerEdgeColor', colNz);
    plot(ax, years, damages(3, :), '-o', ...
        'Color', colLowCcs, 'LineWidth', 2.0, 'MarkerSize', 5.5, ...
        'MarkerFaceColor', 'w', 'MarkerEdgeColor', colLowCcs);

    set(ax, 'XTick', years, 'FontSize', 10, 'Box', 'off', 'TickDir', 'out');
    xlim(ax, [2021, 2057]);
    ylim(ax, [0, 20]);
    yticks(ax, 0:5:20);
    xlabel(ax, 'Year', 'FontSize', 10.5, 'FontWeight', 'bold');
    ylabel(ax, sprintf('National Annual Health Damages\n(2011 US$ Billion / yr)'), ...
        'FontSize', 10.5, 'FontWeight', 'bold');
    title(ax, 'National Annual non-CO2 Health Damages (Legacy Emission Factors)', ...
        'FontSize', 12.5, 'FontWeight', 'bold', 'Color', colDark);
    grid(ax, 'on');
    ax.GridColor = [0.55, 0.58, 0.64];
    ax.GridAlpha = 0.18;
    ax.XGrid = 'off';

    endLabels = {
        'Reference', damages(1, end), colReference
        'NZ', damages(2, end), colNz
        'NZ-LowCCS', damages(3, end), colLowCcs
    };
    for i = 1:size(endLabels, 1)
        text(ax, 2050.8, endLabels{i, 2}, ...
            sprintf('%s\n$%.2fB/yr', endLabels{i, 1}, endLabels{i, 2}), ...
            'HorizontalAlignment', 'left', 'VerticalAlignment', 'middle', ...
            'FontSize', 9, 'FontWeight', 'bold', 'Color', endLabels{i, 3});
    end

    scale_figure_fonts(fig);
    exportgraphics(fig, outPng, 'Resolution', 300);
    close(fig);
    fprintf('Saved %s\n', outPng);
    fprintf('Saved %s\n', fullfile(numDir, 'P5_old_efs_trajectory_2021_2050.csv'));
end
