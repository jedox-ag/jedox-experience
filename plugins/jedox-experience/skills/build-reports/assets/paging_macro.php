<?php
/*
 * Paging macro for a DynaRange over a large dimension - Jedox Web report macro (Jedox 2026.1).
 *
 * Attribution: taken as-is from the Jedox Cook Book recipe for paging large dimensions
 * (scripts/paging_macro.php), which corrects the macro of the 2021 Jedox Cook Book "Performance in Jedox WEB
 * Reports", chapter "Handling large dimensions > Paging". Two defects of the published version are fixed and
 * marked FIX. How to wire it: references/paging-large-dimensions.md.
 *
 * Prerequisites in the report (named ranges, best on the Parameter sheet):
 *   rConn        connection string, e.g. "localhost/Biker"   (in this skill's reports: rngDB)
 *   rPaging      rows per page: fixed 10 or =@varPaging
 *   rStart       offset of the current page, 0-based: =@varStart
 *   rSubsetsize  =PALO.SUBSETSIZE(... the DynaRange's subset, WITHOUT the two limit arguments ...)
 *   rmaxPage     =ROUNDUP(rSubsetsize/rPaging,0)
 *   rcurrentPage =IFERROR(rStart/rPaging+1,"1")
 *   rlastpage    =rmaxPage*rPaging-rPaging
 *
 * Button assignment (left to right): _firstpage_Click, _btnPrevious_Click,
 * _btnNext_Click, _lastpage_Click.
 *
 * All named ranges are referenced with the exact spelling above. Do not change the
 * case in one place only - see FIX 1.
 */

/**
 * Write a value into the cell a named range points to.
 * Works for single-cell named ranges on the ACTIVE sheet: named ranges on a Parameter sheet
 * must be addressed on that sheet (see the reference, Traps), or the write lands on the wrong sheet silently.
 */
function setRange( $namedCell, $newValue ) {
    // get the reference the named range points to, e.g. "Sheet1!$B$4"
    $currentrange = activeworkbook()->names->item( $namedCell )->refers_to;
    // strip the sheet name and the absolute markers
    $absolutecell = explode( "!", $currentrange );
    $currentcell  = str_replace( "$", "", $absolutecell[1] );
    // write the value into that cell
    activesheet()->range( $currentcell )->value = $newValue;
}

function _btnPrevious_Click () {
    $currentStart  = activeworkbook()->names->item( 'rStart' )->value;
    $currentPaging = activeworkbook()->names->item( 'rPaging' )->value;
    $newStart      = $currentStart - $currentPaging;

    if ( $newStart < 0 ) {
        return __msgbox( "You have reached the first page." );
    }
    setRange( 'rStart', $newStart );
    return true;
}

function _btnNext_Click () {
    $currentStart  = activeworkbook()->names->item( 'rStart' )->value;
    $currentPaging = activeworkbook()->names->item( 'rPaging' )->value;
    $subsetsize    = activeworkbook()->names->item( 'rSubsetsize' )->value;
    $newStart      = $currentStart + $currentPaging;

    // FIX 2: the cook-book uses ">" here, which allows an offset equal to the
    // element count and therefore one empty page at the end
    // (20 elements, 10 per page, start 10 -> newStart 20 is NOT > 20).
    if ( $newStart >= $subsetsize ) {
        return __msgbox( "You have reached the last page." );
    }
    setRange( 'rStart', $newStart );
    return true;
}

function _firstpage_Click () {
    setRange( 'rStart', 0 );
    return true;
}

function _lastpage_Click () {
    // FIX 1: the cook-book reads 'rlastPage' while the named range it documents is
    // 'rlastpage'. Keep one spelling in the report and in this file.
    $lastPage = activeworkbook()->names->item( 'rlastpage' )->value;
    setRange( 'rStart', $lastPage );
    return true;
}
