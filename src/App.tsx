import React from 'react';
import { Closing, Facts, FileCard, Group, Header, Link, NavLink, Route, Routes, Row, Rows } from '@instinct/files';

const options = [
    { name: 'First option', detail: 'The useful facts, together.' },
    { name: 'Second option', detail: 'A closer look at the alternative.' },
];

function Overview() {
    return <Group label="Worth a look" heading>
        <Rows>
            {options.map((option, index) => <Row key={option.name} number={index + 1} name={option.name} detail={option.detail} />)}
        </Rows>
        <Link className="file-button is-compact" data-variant="secondary" to="/details">About this view</Link>
    </Group>;
}

function Details() {
    return <Group label="A closer look" heading>
        <Facts items={[{ label: 'Details', value: 'Open each option to compare the facts.' }, { label: 'Your choices', value: 'Changes here stay in this page. To ask for something, reply in your conversation.' }]} />
        <Link className="file-button is-compact" data-variant="secondary" to="/">Back to overview</Link>
    </Group>;
}

export function App() {
    return <FileCard>
        <Header title="A clearer view" fact={`${options.length} options to compare`} />
        <nav className="file-nav" aria-label="File pages"><NavLink to="/" end>Overview</NavLink><NavLink to="/details">Details</NavLink></nav>
        <Routes><Route path="/" element={<Overview />} /><Route path="/details" element={<Details />} /></Routes>
        <Closing>Nothing is ordered or sent from this page.</Closing>
    </FileCard>;
}
