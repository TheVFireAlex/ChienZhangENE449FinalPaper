function make_p2_nh3_beccs_hotspot_map()
% Figure P2: plant NH3 damages map + NJ-PA zoom

    repoDir  = fileparts(fileparts(fileparts(mfilename('fullpath'))));
    numDir   = fullfile(repoDir, 'results', 'tables');
    shpZip   = fullfile(repoDir, 'data', 'inputs', 'cb_2023_us_state_5m.zip');
    cntyZip  = fullfile(repoDir, 'data', 'inputs', 'cb_2023_us_county_5m.zip');
    outDir   = fullfile(repoDir, 'results', 'figures');
    if ~exist(outDir, 'dir'), mkdir(outDir); end
    outPng   = fullfile(outDir, 'P2_nh3_beccs_hotspot_map_core.png');

    Tp = readtable(fullfile(numDir, 'plant_nh3_beccs_mcneil_median_2050.csv'), 'TextType', 'string');
    Ts = readtable(fullfile(numDir, 'state_sensitivity_factors_2050.csv'), 'TextType', 'string');

    % skip tiny plants (<$0.1M/yr) so map stays readable
    A = Tp(Tp.nh3_mcneil_med_dmg_M > 0.1, :);
    A = sortrows(A, 'nh3_mcneil_med_dmg_M', 'ascend');

    top5States = Ts.state(1:5);
    top5Plants = Tp(1:5, :);

    oldWarn = warning('off', 'MATLAB:polyshape:repairedBySimplify');
    warnCleanup = onCleanup(@() warning(oldWarn));
    [statePolys, stateAbbrs] = load_census_states_shp(shpZip);
    % NJ + eastern PA bbox
    inBbox = [-76.05, -73.60, 38.85, 41.45];
    [cntyPolys, cntyStates, ~] = load_census_counties_shp(cntyZip, ["PA", "NJ", "NY", "DE", "MD"], inBbox);

    fig = figure('Visible', 'off', 'Color', 'w', 'Units', 'inches', 'Position', [0.5 0.5 10.6 5.0]);
    try, theme(fig, 'light'); catch, end
    set(fig, 'DefaultAxesFontName', 'Helvetica', 'DefaultTextFontName', 'Helvetica');

    % Panel A
    ax = axes(fig, 'Position', [0.055, 0.105, 0.640, 0.815]);
    hold(ax, 'on');

    colStateFill = [243, 244, 246] / 255;
    colStateEdge = [203, 213, 225] / 255;
    colTop5Fill  = [254, 243, 199] / 255;
    colTop5Edge  = [180,  83,   9] / 255;

    colBio   = [ 13, 148, 136] / 255;
    colCoal  = [ 30,  58,  95] / 255;
    colGas   = [217, 119,   6] / 255;
    colDark  = [ 31,  41,  55] / 255;
    colCity  = [ 75,  85,  99] / 255;

    for pass = 1:2
        for k = 1:numel(stateAbbrs)
            isTop5 = ismember(stateAbbrs(k), top5States);
            if (pass == 1 && isTop5) || (pass == 2 && ~isTop5), continue; end
            if isTop5
                plot(ax, statePolys{k}, 'FaceColor', colTop5Fill, 'FaceAlpha', 0.9, ...
                    'EdgeColor', colTop5Edge, 'LineWidth', 1.1, 'HandleVisibility', 'off');
            else
                plot(ax, statePolys{k}, 'FaceColor', colStateFill, 'FaceAlpha', 1.0, ...
                    'EdgeColor', colStateEdge, 'LineWidth', 0.65, 'HandleVisibility', 'off');
            end
        end
    end

    % keep bubble scale same across both panels
    scaleArea = 1.65;
    sz = max(scaleArea * A.nh3_mcneil_med_dmg_M, 5.0);
    cMat = zeros(height(A), 3);
    cMat(A.dominant_nh3_fuel == "Biomass", :) = repmat(colBio,  sum(A.dominant_nh3_fuel == "Biomass"), 1);
    cMat(A.dominant_nh3_fuel == "Coal",    :) = repmat(colCoal, sum(A.dominant_nh3_fuel == "Coal"),    1);
    cMat(A.dominant_nh3_fuel == "Gas",     :) = repmat(colGas,  sum(A.dominant_nh3_fuel == "Gas"),     1);

    scatter(ax, A.lon, A.lat, sz, cMat, 'filled', 'MarkerFaceAlpha', 0.72, ...
        'MarkerEdgeColor', [1 1 1], 'LineWidth', 0.4, 'HandleVisibility', 'off');

    cities = {
        'New York / Newark', 40.713, -74.006, 0.8, 1.4;
        'Philadelphia',      39.953, -75.165, 1.0, -1.6;
        'Chicago',           41.878, -87.630, 1.4, 1.8;
        'Houston',           29.760, -95.370, 0.9, -1.7;
        'Miami',             25.762, -80.192, -3.8, -0.3;
    };
    for ci = 1:size(cities, 1)
        cName = cities{ci, 1};
        clat  = cities{ci, 2};
        clon  = cities{ci, 3};
        dx    = cities{ci, 4};
        dy    = cities{ci, 5};
        plot(ax, clon, clat, 'd', 'MarkerSize', 5.5, 'MarkerFaceColor', colDark, 'MarkerEdgeColor', 'w', 'HandleVisibility', 'off');
        if ci >= 3
            plot(ax, [clon, clon + dx*0.65], [clat, clat + dy*0.65], '-', 'Color', colCity, 'LineWidth', 0.75, 'HandleVisibility', 'off');
            text(ax, clon + dx, clat + dy, cName, 'FontSize', 9.5, 'FontWeight', 'bold', 'Color', colCity, 'HorizontalAlignment', 'center');
        end
    end

    stPos = {
        'TX', 31.3, -99.4, sprintf('#3 TX\n$%.0fM/yr', Ts.nh3_mcneil_med_dmg_M(Ts.state=="TX"));
        'IL', 39.6, -89.4, sprintf('#4 IL\n$%.0fM/yr', Ts.nh3_mcneil_med_dmg_M(Ts.state=="IL"));
        'FL', 28.0, -82.3, sprintf('#5 FL\n$%.0fM/yr', Ts.nh3_mcneil_med_dmg_M(Ts.state=="FL"));
        'PA', 41.65, -78.9, sprintf('#1 PA\n$%.0fM/yr', Ts.nh3_mcneil_med_dmg_M(Ts.state=="PA"));
        'NJ', 39.6, -71.3, sprintf('#2 NJ\n$%.0fM/yr', Ts.nh3_mcneil_med_dmg_M(Ts.state=="NJ"));
    };
    for si = 1:size(stPos, 1)
        text(ax, stPos{si, 3}, stPos{si, 2}, stPos{si, 4}, 'FontSize', 9.2, 'FontWeight', 'bold', ...
            'Color', [146, 64, 14]/255, 'BackgroundColor', [1 1 1 0.85], 'EdgeColor', colTop5Edge, ...
            'Margin', 1.8, 'HorizontalAlignment', 'center');
    end

    % #3 Woodland LFG
    p3 = top5Plants(3, :);
    plot(ax, [p3.lon, p3.lon - 3.6], [p3.lat, p3.lat + 2.4], '-', 'Color', colDark, 'LineWidth', 0.9);
    text(ax, p3.lon - 3.7, p3.lat + 2.5, sprintf('#3 Woodland LFG (IL)\n$%.1fM/yr', ...
        p3.nh3_mcneil_med_dmg_M), 'FontSize', 9.0, 'FontWeight', 'bold', ...
        'Color', colDark, 'BackgroundColor', [1 1 1 0.90], 'EdgeColor', colBio, 'Margin', 2, 'HorizontalAlignment', 'right');

    rectangle(ax, 'Position', [inBbox(1), inBbox(3), inBbox(2)-inBbox(1), inBbox(4)-inBbox(3)], ...
        'EdgeColor', colDark, 'LineWidth', 1.2, 'LineStyle', '--');

    % bubble size key in pacific ocean
    rectangle(ax, 'Position', [-125.1, 31.2, 10.6, 4.3], 'FaceColor', [1 1 1 0.93], ...
        'EdgeColor', [0.75 0.78 0.82], 'LineWidth', 0.8);
    text(ax, -119.8, 34.85, 'NH_3 Damage ($M/yr)', 'FontSize', 8.8, 'FontWeight', 'bold', ...
        'Color', colDark, 'HorizontalAlignment', 'center');
    refVals = [10, 100, 400];
    refX    = [-123.7, -120.5, -116.8];
    for rk = 1:3
        scatter(ax, refX(rk), 33.15, scaleArea * refVals(rk), [0.55 0.62 0.70], 'filled', ...
            'MarkerFaceAlpha', 0.65, 'MarkerEdgeColor', colDark, 'LineWidth', 0.7, 'HandleVisibility', 'off');
        text(ax, refX(rk), 31.75, sprintf('$%dM', refVals(rk)), 'FontSize', 8.5, 'FontWeight', 'bold', ...
            'Color', colDark, 'HorizontalAlignment', 'center');
    end

    hBio  = scatter(ax, NaN, NaN, 70, colBio, 'filled', 'MarkerEdgeColor', 'w');
    hCoal = scatter(ax, NaN, NaN, 70, colCoal, 'filled', 'MarkerEdgeColor', 'w');
    hGas  = scatter(ax, NaN, NaN, 70, colGas, 'filled', 'MarkerEdgeColor', 'w');
    hSt   = patch(ax, NaN, NaN, colTop5Fill, 'EdgeColor', colTop5Edge, 'LineWidth', 1.1);
    lgd = legend(ax, [hBio, hCoal, hGas, hSt], ...
        {'Biomass (BECCS)', 'Coal', 'Gas', 'Top 5 states (51.8%)'}, ...
        'Location', 'southwest', 'Box', 'on', 'Color', 'w', 'FontSize', 9.2);
    lgd.Title.String = 'CCS Plant Fuel';
    lgd.Title.FontSize = 9.2;
    lgd.Title.FontWeight = 'bold';

    xlim(ax, [-125.5, -66.5]);
    ylim(ax, [24.2, 50.0]);
    daspect(ax, [1, cosd(38), 1]);
    xlabel(ax, 'Longitude (°E)', 'FontSize', 11.0, 'FontWeight', 'bold');
    ylabel(ax, 'Latitude (°N)', 'FontSize', 11.0, 'FontWeight', 'bold');
    title(ax, 'A. 2050 Plant-Level NH_3 Damages (NZ, MEA Median)', ...
        'FontSize', 12.2, 'FontWeight', 'bold', 'Color', colDark);
    set(ax, 'Box', 'on', 'FontSize', 10.0, 'TickDir', 'out');

    % Panel B: NJ-PA zoom
    axIn = axes(fig, 'Position', [0.730, 0.105, 0.255, 0.815]);
    hold(axIn, 'on');

    colCntyTop5Edge  = [194, 152,  95] / 255;
    colCntyOtherEdge = [180, 192, 206] / 255;

    for ck = 1:numel(cntyPolys)
        isTop5C = ismember(cntyStates(ck), ["PA", "NJ"]);
        if isTop5C
            fc  = colTop5Fill;
            ec  = colCntyTop5Edge;
            lwC = 0.55;
        else
            fc  = colStateFill;
            ec  = colCntyOtherEdge;
            lwC = 0.50;
        end
        plot(axIn, cntyPolys{ck}, 'FaceColor', fc, 'FaceAlpha', 0.92, ...
            'EdgeColor', ec, 'LineWidth', lwC, 'HandleVisibility', 'off');
    end

    % state borders over counties
    for pass = 1:2
        for k = 1:numel(stateAbbrs)
            if ismember(stateAbbrs(k), ["PA", "NJ", "NY", "DE", "MD"])
                isTop5 = ismember(stateAbbrs(k), ["PA", "NJ"]);
                if (pass == 1 && isTop5) || (pass == 2 && ~isTop5), continue; end
                ec = colStateEdge; lw = 1.0;
                if isTop5, ec = colTop5Edge; lw = 1.4; end
                plot(axIn, statePolys{k}, 'FaceColor', 'none', 'EdgeColor', ec, ...
                    'LineWidth', lw, 'HandleVisibility', 'off');
            end
        end
    end

    inMask = A.lon >= inBbox(1) & A.lon <= inBbox(2) & A.lat >= inBbox(3) & A.lat <= inBbox(4);
    AIn = A(inMask, :);
    szIn = max(scaleArea * AIn.nh3_mcneil_med_dmg_M, 7.0);
    cIn = cMat(inMask, :);
    scatter(axIn, AIn.lon, AIn.lat, szIn, cIn, 'filled', 'MarkerFaceAlpha', 0.78, 'MarkerEdgeColor', 'w', 'LineWidth', 0.5);

    inCities = {
        'New York',     40.713, -74.006, 40.96, -73.68, 'right',  true,  true;
        'Newark',       40.736, -74.172, 40.82, -74.40, 'right',  true,  true;
        'Philadelphia', 39.953, -75.165, 39.95, -75.04, 'left',   true,  false;
        'Trenton',      40.220, -74.760, 40.25, -74.66, 'left',   false, false;
        'Allentown',    40.608, -75.490, 40.72, -75.52, 'right',  false, false;
        'Wilmington',   39.745, -75.547, 39.67, -75.60, 'right',  false, false;
    };
    for ci = 1:size(inCities, 1)
        cName  = inCities{ci, 1};
        clat   = inCities{ci, 2};
        clon   = inCities{ci, 3};
        tlat   = inCities{ci, 4};
        tlon   = inCities{ci, 5};
        cha    = inCities{ci, 6};
        isPrim = inCities{ci, 7};
        hasLd  = inCities{ci, 8};

        if hasLd
            plot(axIn, [clon, tlon], [clat, tlat], '-', 'Color', colCity, 'LineWidth', 0.7, 'HandleVisibility', 'off');
        end
        if isPrim
            ms = 5.5; fs = 9.0; fw = 'bold'; fa = 'normal'; tc = colDark;
        else
            ms = 4.2; fs = 8.4; fw = 'normal'; fa = 'italic'; tc = colCity;
        end
        plot(axIn, clon, clat, 'd', 'MarkerSize', ms, 'MarkerFaceColor', tc, ...
            'MarkerEdgeColor', 'w', 'LineWidth', 0.6, 'HandleVisibility', 'off');
        draw_halo_text(axIn, tlon, tlat, cName, fs, fw, fa, tc, cha);
    end

    % callouts for #1, #2, #4, #5
    callouts = {
        1, -74.60, 41.22, 'right'; % Covanta Essex
        5, -74.42, 40.50, 'right'; % Union County
        4, -75.95, 40.20, 'left';  % Covanta Plymouth
        2, -75.95, 39.32, 'left';  % Covanta Delaware Valley
    };
    for ci = 1:size(callouts, 1)
        idx = callouts{ci, 1};
        tx  = callouts{ci, 2};
        ty  = callouts{ci, 3};
        ha  = callouts{ci, 4};
        pr  = top5Plants(idx, :);
        plot(axIn, [pr.lon, tx], [pr.lat, ty], '-', 'Color', colDark, 'LineWidth', 0.9);
        if idx == 1, lbl = sprintf('#1 Covanta Essex\n$%.1fM/yr (NJ)', pr.nh3_mcneil_med_dmg_M); end
        if idx == 2, lbl = sprintf('#2 Covanta Del. Val.\n$%.1fM/yr (PA)', pr.nh3_mcneil_med_dmg_M); end
        if idx == 4, lbl = sprintf('#4 Covanta Plymouth\n$%.1fM/yr (PA)', pr.nh3_mcneil_med_dmg_M); end
        if idx == 5, lbl = sprintf('#5 Union County\n$%.1fM/yr (NJ)', pr.nh3_mcneil_med_dmg_M); end
        text(axIn, tx, ty, lbl, 'FontSize', 8.5, 'FontWeight', 'bold', 'Color', colDark, ...
            'BackgroundColor', [1 1 1 0.92], 'EdgeColor', colBio, 'Margin', 1.8, 'HorizontalAlignment', ha);
    end

    xlim(axIn, [inBbox(1), inBbox(2)]);
    ylim(axIn, [inBbox(3), inBbox(4)]);
    daspect(axIn, [1, cosd(40.2), 1]);
    xlabel(axIn, 'Longitude (°E)', 'FontSize', 10.5, 'FontWeight', 'bold');
    ylabel(axIn, 'Latitude (°N)', 'FontSize', 10.5, 'FontWeight', 'bold');
    title(axIn, 'B. NJ–PA Corridor', 'FontSize', 12.2, 'FontWeight', 'bold', 'Color', colDark);
    set(axIn, 'Box', 'on', 'FontSize', 9.5, 'TickDir', 'out', 'XTick', [-76 -75 -74], 'YTick', [39 39.5 40 40.5 41]);

    exportgraphics(fig, outPng, 'Resolution', 300);
    close(fig);
    fprintf('Saved %s\n', outPng);
end

function [polys, abbrs] = load_census_states_shp(zipPath)
    tmpDir = tempname;
    mkdir(tmpDir);
    cleanupObj = onCleanup(@() rmdir(tmpDir, 's'));
    unzip(zipPath, tmpDir);

    dbfFile = fullfile(tmpDir, 'cb_2023_us_state_5m.dbf');
    shpFile = fullfile(tmpDir, 'cb_2023_us_state_5m.shp');

    fidDbf = fopen(dbfFile, 'rb');
    dbfBytes = fread(fidDbf, inf, '*uint8');
    fclose(fidDbf);

    nRec = double(typecast(dbfBytes(5:8), 'uint32'));
    hLen = double(typecast(dbfBytes(9:10), 'uint16'));
    rLen = double(typecast(dbfBytes(11:12), 'uint16'));

    pos = 33;
    stuspsOffset = 0; stuspsWidth = 0; curOffset = 2;
    while dbfBytes(pos) ~= 13
        fNameRaw = dbfBytes(pos : pos+10);
        zIdx = find(fNameRaw == 0, 1);
        if ~isempty(zIdx), fName = char(fNameRaw(1:zIdx-1)'); else, fName = char(fNameRaw'); end
        fWidth = double(dbfBytes(pos + 16));
        if strcmp(fName, 'STUSPS')
            stuspsOffset = curOffset; stuspsWidth = fWidth;
        end
        curOffset = curOffset + fWidth;
        pos = pos + 32;
    end

    allAbbrs = strings(nRec, 1);
    for i = 1:nRec
        recStart = hLen + (i - 1) * rLen + 1;
        rawStr = char(dbfBytes(recStart + stuspsOffset - 1 : recStart + stuspsOffset + stuspsWidth - 2)');
        allAbbrs(i) = strtrim(string(rawStr));
    end

    fidShp = fopen(shpFile, 'rb');
    shpBytes = fread(fidShp, inf, '*uint8');
    fclose(fidShp);

    excludeMap = ["AK", "HI", "PR", "VI", "GU", "MP", "AS"];
    polys = {}; abbrs = strings(0, 1);
    p = 101; recIdx = 0; nTotal = numel(shpBytes);
    while p <= nTotal
        recIdx = recIdx + 1;
        lenWords = double(swapbytes(typecast(shpBytes(p+4 : p+7), 'uint32')));
        bodyLen  = lenWords * 2;
        bStart   = p + 8;
        shapeType = typecast(shpBytes(bStart : bStart+3), 'int32');
        if shapeType == 5 && ~ismember(allAbbrs(recIdx), excludeMap)
            numParts  = double(typecast(shpBytes(bStart+36 : bStart+39), 'int32'));
            numPoints = double(typecast(shpBytes(bStart+40 : bStart+43), 'int32'));
            partsIdx  = double(typecast(shpBytes(bStart+44 : bStart+44+4*numParts-1), 'int32'));
            ptStart   = bStart + 44 + 4 * numParts;
            xyFlat    = typecast(shpBytes(ptStart : ptStart + 16*numPoints - 1), 'double');
            xAll = xyFlat(1:2:end); yAll = xyFlat(2:2:end);
            xCell = cell(numParts, 1); yCell = cell(numParts, 1);
            partEnds = [partsIdx(2:end); numPoints];
            for r = 1:numParts
                i1 = partsIdx(r) + 1; i2 = partEnds(r);
                xCell{r} = xAll(i1:i2); yCell{r} = yAll(i1:i2);
            end
            polys{end+1, 1} = polyshape(xCell, yCell); %#ok<AGROW>
            abbrs(end+1, 1) = allAbbrs(recIdx); %#ok<AGROW>
        end
        p = bStart + bodyLen;
    end
end

function [polys, states, geoids] = load_census_counties_shp(zipPath, targetStates, bbox)
    tmpDir = tempname;
    mkdir(tmpDir);
    cleanupObj = onCleanup(@() rmdir(tmpDir, 's'));
    unzip(zipPath, tmpDir);

    dbfFile = fullfile(tmpDir, 'cb_2023_us_county_5m.dbf');
    shpFile = fullfile(tmpDir, 'cb_2023_us_county_5m.shp');

    fidDbf = fopen(dbfFile, 'rb');
    dbfBytes = fread(fidDbf, inf, '*uint8');
    fclose(fidDbf);

    nRec = double(typecast(dbfBytes(5:8), 'uint32'));
    hLen = double(typecast(dbfBytes(9:10), 'uint16'));
    rLen = double(typecast(dbfBytes(11:12), 'uint16'));

    pos = 33;
    stuspsOffset = 0; stuspsWidth = 0;
    geoidOffset  = 0; geoidWidth  = 0;
    curOffset = 2;
    while dbfBytes(pos) ~= 13
        fNameRaw = dbfBytes(pos : pos+10);
        zIdx = find(fNameRaw == 0, 1);
        if ~isempty(zIdx), fName = char(fNameRaw(1:zIdx-1)'); else, fName = char(fNameRaw'); end
        fWidth = double(dbfBytes(pos + 16));
        if strcmp(fName, 'STUSPS')
            stuspsOffset = curOffset; stuspsWidth = fWidth;
        elseif strcmp(fName, 'GEOID')
            geoidOffset = curOffset; geoidWidth = fWidth;
        end
        curOffset = curOffset + fWidth;
        pos = pos + 32;
    end

    allStates = strings(nRec, 1);
    allGeoids = strings(nRec, 1);
    for i = 1:nRec
        recStart = hLen + (i - 1) * rLen + 1;
        allStates(i) = strtrim(string(char(dbfBytes(recStart + stuspsOffset - 1 : recStart + stuspsOffset + stuspsWidth - 2)')));
        allGeoids(i) = strtrim(string(char(dbfBytes(recStart + geoidOffset - 1 : recStart + geoidOffset + geoidWidth - 2)')));
    end

    fidShp = fopen(shpFile, 'rb');
    shpBytes = fread(fidShp, inf, '*uint8');
    fclose(fidShp);

    polys = {}; states = strings(0, 1); geoids = strings(0, 1);
    p = 101; recIdx = 0; nTotal = numel(shpBytes);
    while p <= nTotal
        recIdx = recIdx + 1;
        lenWords = double(swapbytes(typecast(shpBytes(p+4 : p+7), 'uint32')));
        bodyLen  = lenWords * 2;
        bStart   = p + 8;
        shapeType = typecast(shpBytes(bStart : bStart+3), 'int32');
        if shapeType == 5 && ismember(allStates(recIdx), targetStates)
            numParts  = double(typecast(shpBytes(bStart+36 : bStart+39), 'int32'));
            numPoints = double(typecast(shpBytes(bStart+40 : bStart+43), 'int32'));
            partsIdx  = double(typecast(shpBytes(bStart+44 : bStart+44+4*numParts-1), 'int32'));
            ptStart   = bStart + 44 + 4 * numParts;
            xyFlat    = typecast(shpBytes(ptStart : ptStart + 16*numPoints - 1), 'double');
            xAll = xyFlat(1:2:end); yAll = xyFlat(2:2:end);
            if max(xAll) >= bbox(1) && min(xAll) <= bbox(2) && max(yAll) >= bbox(3) && min(yAll) <= bbox(4)
                xCell = cell(numParts, 1); yCell = cell(numParts, 1);
                partEnds = [partsIdx(2:end); numPoints];
                for r = 1:numParts
                    i1 = partsIdx(r) + 1; i2 = partEnds(r);
                    xCell{r} = xAll(i1:i2); yCell{r} = yAll(i1:i2);
                end
                polys{end+1, 1}  = polyshape(xCell, yCell); %#ok<AGROW>
                states(end+1, 1) = allStates(recIdx); %#ok<AGROW>
                geoids(end+1, 1) = allGeoids(recIdx); %#ok<AGROW>
            end
        end
        p = bStart + bodyLen;
    end
end

function draw_halo_text(ax, x, y, str, fontSize, fontWeight, fontAngle, color, ha)
    dx = 0.014; dy = 0.011;
    offs = [-dx, -dy; -dx, dy; dx, -dy; dx, dy];
    for k = 1:4
        text(ax, x + offs(k, 1), y + offs(k, 2), str, 'FontSize', fontSize, ...
            'FontWeight', fontWeight, 'FontAngle', fontAngle, 'Color', 'w', ...
            'HorizontalAlignment', ha, 'VerticalAlignment', 'middle');
    end
    text(ax, x, y, str, 'FontSize', fontSize, 'FontWeight', fontWeight, ...
        'FontAngle', fontAngle, 'Color', color, 'HorizontalAlignment', ha, ...
        'VerticalAlignment', 'middle');
end
