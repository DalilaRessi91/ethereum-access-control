// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract PluginWallet {
    address public owner;
    mapping(address => bool) public plugins;

    constructor() payable {
        owner = msg.sender;
    }

    receive() external payable {}

    function addPlugin(address plugin) external {
        require(msg.sender == owner);
        plugins[plugin] = true;
    }

    function runPlugin(address plugin, bytes calldata data) external {
        require(plugin.code.length > 0);
        (bool ok, ) = plugin.delegatecall(data);
        require(ok);
    }
}
